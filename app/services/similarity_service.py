from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from app.core.config import Settings
from app.services.face_engine import ArcFaceEngine, DetectedFace, FaceNotFoundError
from app.services.result_renderer import ComparisonResultRenderer
from app.utils.images import LoadedImage
from app.utils.scoring import cosine_to_percentage, mean_value


@dataclass(slots=True)
class ComparedReference(DetectedFace):
    cosine_similarity: float = 0.0
    similarity_percentage: float = 0.0
    is_match: bool = False


@dataclass(slots=True)
class FailedReference:
    filename: str
    reason: str


class FaceSimilarityService:
    def __init__(
        self,
        settings: Settings,
        engine: ArcFaceEngine,
        renderer: ComparisonResultRenderer,
    ) -> None:
        self.settings = settings
        self.engine = engine
        self.renderer = renderer

    def warmup(self) -> None:
        self.engine.warmup()

    def compare(
        self,
        probe_image: LoadedImage,
        reference_images: list[LoadedImage],
        similarity_threshold: float | None,
        skip_invalid_references: bool,
        save_result_image: bool,
    ) -> dict:
        started = perf_counter()
        threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else self.settings.default_similarity_threshold
        )

        probe_face = self.engine.detect_primary_face(probe_image)
        compared_references: list[ComparedReference] = []
        failures: list[FailedReference] = []

        for reference_image in reference_images:
            try:
                detected_face = self.engine.detect_primary_face(reference_image)
            except FaceNotFoundError as exc:
                if not skip_invalid_references:
                    raise
                failures.append(
                    FailedReference(filename=reference_image.filename, reason=str(exc))
                )
                continue

            cosine_similarity = self.engine.compute_similarity(
                probe_face.embedding,
                detected_face.embedding,
            )
            compared_references.append(
                ComparedReference(
                    filename=detected_face.filename,
                    width=detected_face.width,
                    height=detected_face.height,
                    bbox=detected_face.bbox,
                    detection_score=detected_face.detection_score,
                    embedding=detected_face.embedding,
                    image_rgb=detected_face.image_rgb,
                    face_count_detected=detected_face.face_count_detected,
                    warnings=detected_face.warnings,
                    cosine_similarity=cosine_similarity,
                    similarity_percentage=cosine_to_percentage(cosine_similarity),
                    is_match=cosine_similarity >= threshold,
                )
            )

        if not compared_references:
            raise FaceNotFoundError("No valid reference faces were available for comparison.")

        mean_similarity = mean_value(item.cosine_similarity for item in compared_references)
        request_id = uuid4().hex
        relative_result_path: str | None = None

        if save_result_image:
            relative_result_path = self._save_result_image(
                request_id=request_id,
                probe_face=probe_face,
                reference_faces=compared_references,
                mean_similarity=mean_similarity,
            )

        processing_time_ms = round((perf_counter() - started) * 1000, 2)
        return {
            "request_id": request_id,
            "probe_face": probe_face,
            "reference_faces": compared_references,
            "failures": failures,
            "summary": {
                "model_name": self.settings.model_name,
                "execution_providers": self.engine.provider_names,
                "compared_reference_count": len(compared_references),
                "failed_reference_count": len(failures),
                "mean_cosine_similarity": round(mean_similarity, 4),
                "mean_similarity_percentage": cosine_to_percentage(mean_similarity),
                "decision_threshold": round(threshold, 4),
                "decision_threshold_percentage_hint": cosine_to_percentage(threshold),
                "is_match": mean_similarity >= threshold,
                "processing_time_ms": processing_time_ms,
                "result_image_path": relative_result_path,
            },
        }

    def _save_result_image(
        self,
        request_id: str,
        probe_face: DetectedFace,
        reference_faces: list[ComparedReference],
        mean_similarity: float,
    ) -> str:
        now = datetime.now()
        relative_dir = Path(str(now.year), f"{now.month:02d}", f"{now.day:02d}")
        target_dir = self.settings.output_dir / relative_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target_file = target_dir / f"{request_id}.png"
        image_bytes = self.renderer.render(
            probe_face=probe_face,
            reference_faces=reference_faces,
            mean_similarity=mean_similarity,
        )
        target_file.write_bytes(image_bytes)
        return (relative_dir / target_file.name).as_posix()
