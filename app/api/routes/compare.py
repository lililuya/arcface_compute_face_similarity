from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status

from app.core.config import get_settings
from app.schemas.compare import BoundingBox, CompareResponse, FailedImage, ProcessedImage
from app.services.face_engine import (
    ArcFaceEngine,
    DependencyMissingError,
    FaceEngineError,
    FaceNotFoundError,
)
from app.services.result_renderer import ComparisonResultRenderer
from app.services.similarity_service import FaceSimilarityService
from app.utils.images import load_upload_image, sanitize_filename

router = APIRouter(prefix="/face-similarity", tags=["face-similarity"])


@lru_cache
def get_similarity_service() -> FaceSimilarityService:
    settings = get_settings()
    return FaceSimilarityService(
        settings=settings,
        engine=ArcFaceEngine(settings),
        renderer=ComparisonResultRenderer(),
    )


@router.post(
    "/compare",
    response_model=CompareResponse,
    summary="Compare one generated image against multiple original images",
)
async def compare_faces(
    request: Request,
    generated_image: Annotated[
        UploadFile,
        File(description="Generated image containing one main face."),
    ],
    reference_images: Annotated[
        list[UploadFile],
        File(description="One or more original reference images."),
    ],
    similarity_threshold: Annotated[
        float | None,
        Form(
            description="Cosine similarity threshold for the final mean score. Recommended range: 0.3 to 0.5."
        ),
    ] = None,
    skip_invalid_references: Annotated[
        bool,
        Form(
            description="When true, reference images without faces are skipped instead of failing the whole request."
        ),
    ] = True,
    save_result_image: Annotated[
        bool,
        Form(description="When true, the service writes a visual report into the outputs directory."),
    ] = True,
):
    """
    Upload one generated image and multiple reference images, then compute ArcFace cosine
    similarity for each pair. The service averages the similarities to form the final decision.
    """

    settings = get_settings()
    if not reference_images:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="reference_images must contain at least one file.",
        )
    if len(reference_images) > settings.max_reference_images:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"reference_images cannot exceed {settings.max_reference_images} files.",
        )
    if similarity_threshold is not None and not -1.0 <= similarity_threshold <= 1.0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="similarity_threshold must be between -1.0 and 1.0.",
        )

    probe_image = await load_upload_image(generated_image, settings.max_image_size_mb)
    loaded_references = []
    preload_failures: list[FailedImage] = []
    for reference_image in reference_images:
        try:
            loaded_image = await load_upload_image(
                reference_image,
                settings.max_image_size_mb,
            )
        except HTTPException as exc:
            if not skip_invalid_references:
                raise
            preload_failures.append(
                FailedImage(
                    filename=sanitize_filename(reference_image.filename, "image.jpg"),
                    reason=str(exc.detail),
                )
            )
            continue
        loaded_references.append(loaded_image)

    try:
        result = get_similarity_service().compare(
            probe_image=probe_image,
            reference_images=loaded_references,
            similarity_threshold=similarity_threshold,
            skip_invalid_references=skip_invalid_references,
            save_result_image=save_result_image,
        )
    except DependencyMissingError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except FaceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except FaceEngineError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    result_image_path = result["summary"]["result_image_path"]
    result_image_url = None
    if result_image_path:
        result_image_url = str(request.url_for("outputs", path=result_image_path))

    return CompareResponse(
        request_id=result["request_id"],
        generated_image=_to_processed_image(result["probe_face"]),
        reference_images=[
            _to_processed_image(reference_face)
            for reference_face in result["reference_faces"]
        ],
        failures=preload_failures
        + [
            FailedImage(filename=item.filename, reason=item.reason)
            for item in result["failures"]
        ],
        summary={
            **result["summary"],
            "failed_reference_count": len(preload_failures) + result["summary"]["failed_reference_count"],
            "result_image_url": result_image_url,
        },
    )


def _to_processed_image(face) -> ProcessedImage:
    return ProcessedImage(
        filename=face.filename,
        width=face.width,
        height=face.height,
        face_count_detected=face.face_count_detected,
        face_selection_strategy="largest_face_by_area",
        detection_score=round(face.detection_score, 4),
        bbox=BoundingBox(
            x1=round(face.bbox[0], 2),
            y1=round(face.bbox[1], 2),
            x2=round(face.bbox[2], 2),
            y2=round(face.bbox[3], 2),
        ),
        warnings=face.warnings,
        cosine_similarity=(
            None
            if getattr(face, "cosine_similarity", None) is None
            else round(face.cosine_similarity, 4)
        ),
        similarity_percentage=getattr(face, "similarity_percentage", None),
        is_match=getattr(face, "is_match", None),
    )
