from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field

import numpy as np

from app.core.config import Settings
from app.utils.images import LoadedImage

logger = logging.getLogger(__name__)


class FaceEngineError(RuntimeError):
    """Base error for face engine failures."""


class DependencyMissingError(FaceEngineError):
    """Raised when runtime dependencies are missing."""


class FaceNotFoundError(FaceEngineError):
    """Raised when no face can be found in an image."""


@dataclass(slots=True)
class DetectedFace:
    filename: str
    width: int
    height: int
    bbox: tuple[float, float, float, float]
    detection_score: float
    embedding: np.ndarray
    image_rgb: np.ndarray
    face_count_detected: int
    warnings: list[str] = field(default_factory=list)


class ArcFaceEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._analyzer = None
        self._provider_names: list[str] = []
        self._init_lock = threading.Lock()

    @property
    def provider_names(self) -> list[str]:
        self._ensure_ready()
        return list(self._provider_names)

    def warmup(self) -> None:
        self._ensure_ready()

    def _ensure_ready(self):
        if self._analyzer is not None:
            return self._analyzer
        with self._init_lock:
            if self._analyzer is not None:
                return self._analyzer

            try:
                import onnxruntime
                from insightface.app import FaceAnalysis
            except ImportError as exc:
                raise DependencyMissingError(
                    "Please install insightface and onnxruntime before starting the service."
                ) from exc

            available_providers = onnxruntime.get_available_providers()
            providers = [
                provider
                for provider in self.settings.execution_providers
                if provider in available_providers
            ]
            if not providers:
                providers = ["CPUExecutionProvider"]

            ctx_id = -1 if providers == ["CPUExecutionProvider"] else 0
            logger.info(
                "Initializing FaceAnalysis with model=%s providers=%s",
                self.settings.model_name,
                providers,
            )
            analyzer = FaceAnalysis(
                name=self.settings.model_name,
                root=str(self.settings.model_root),
                allowed_modules=["detection", "recognition"],
                providers=providers,
            )
            analyzer.prepare(
                ctx_id=ctx_id,
                det_thresh=self.settings.detection_threshold,
                det_size=self.settings.detection_size,
            )
            self._analyzer = analyzer
            self._provider_names = providers
        return self._analyzer

    def detect_primary_face(self, image: LoadedImage) -> DetectedFace:
        analyzer = self._ensure_ready()
        faces = analyzer.get(image.bgr, max_num=self.settings.max_faces_per_image)
        if not faces:
            raise FaceNotFoundError(f"No face detected in {image.filename}.")

        warnings: list[str] = []
        if len(faces) > 1:
            warnings.append(
                f"Detected {len(faces)} faces, using the largest face by area."
            )

        primary = max(
            faces,
            key=lambda face: float(
                (face.bbox[2] - face.bbox[0]) * (face.bbox[3] - face.bbox[1])
            ),
        )

        embedding = getattr(primary, "normed_embedding", None)
        if embedding is None:
            raw_embedding = getattr(primary, "embedding", None)
            if raw_embedding is None:
                raise FaceEngineError(f"Embedding not available for {image.filename}.")
            embedding = raw_embedding / np.linalg.norm(raw_embedding)

        return DetectedFace(
            filename=image.filename,
            width=image.width,
            height=image.height,
            bbox=tuple(float(value) for value in primary.bbox.tolist()),
            detection_score=float(primary.det_score),
            embedding=np.asarray(embedding, dtype=np.float32),
            image_rgb=image.rgb,
            face_count_detected=len(faces),
            warnings=warnings,
        )

    @staticmethod
    def compute_similarity(left_embedding: np.ndarray, right_embedding: np.ndarray) -> float:
        return float(np.dot(left_embedding, right_embedding))

