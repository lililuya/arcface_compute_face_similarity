from __future__ import annotations

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x1: float = Field(..., description="Left coordinate")
    y1: float = Field(..., description="Top coordinate")
    x2: float = Field(..., description="Right coordinate")
    y2: float = Field(..., description="Bottom coordinate")


class ProcessedImage(BaseModel):
    filename: str
    width: int
    height: int
    face_count_detected: int
    face_selection_strategy: str
    detection_score: float
    bbox: BoundingBox
    warnings: list[str] = Field(default_factory=list)
    cosine_similarity: float | None = None
    similarity_percentage: float | None = None
    is_match: bool | None = None


class FailedImage(BaseModel):
    filename: str
    reason: str


class ComparisonSummary(BaseModel):
    model_name: str
    execution_providers: list[str]
    compared_reference_count: int
    failed_reference_count: int
    mean_cosine_similarity: float
    mean_similarity_percentage: float
    decision_threshold: float
    decision_threshold_percentage_hint: float
    is_match: bool
    processing_time_ms: float
    result_image_path: str | None = None
    result_image_url: str | None = None


class CompareResponse(BaseModel):
    request_id: str
    generated_image: ProcessedImage
    reference_images: list[ProcessedImage]
    failures: list[FailedImage] = Field(default_factory=list)
    summary: ComparisonSummary

    model_config = {
        "json_schema_extra": {
            "example": {
                "request_id": "530cc5e3c2b34d0b94ef2b9899f0118e",
                "generated_image": {
                    "filename": "generated.png",
                    "width": 1024,
                    "height": 1024,
                    "face_count_detected": 1,
                    "face_selection_strategy": "largest_face_by_area",
                    "detection_score": 0.9984,
                    "bbox": {
                        "x1": 224.8,
                        "y1": 182.1,
                        "x2": 811.5,
                        "y2": 912.4,
                    },
                    "warnings": [],
                },
                "reference_images": [
                    {
                        "filename": "origin_1.jpg",
                        "width": 960,
                        "height": 1280,
                        "face_count_detected": 1,
                        "face_selection_strategy": "largest_face_by_area",
                        "detection_score": 0.9961,
                        "bbox": {
                            "x1": 130.2,
                            "y1": 210.7,
                            "x2": 730.9,
                            "y2": 1034.1,
                        },
                        "warnings": [],
                        "cosine_similarity": 0.6415,
                        "similarity_percentage": 82.08,
                        "is_match": True,
                    }
                ],
                "failures": [],
                "summary": {
                    "model_name": "buffalo_l",
                    "execution_providers": ["CPUExecutionProvider"],
                    "compared_reference_count": 1,
                    "failed_reference_count": 0,
                    "mean_cosine_similarity": 0.6415,
                    "mean_similarity_percentage": 82.08,
                    "decision_threshold": 0.35,
                    "decision_threshold_percentage_hint": 67.5,
                    "is_match": True,
                    "processing_time_ms": 428.24,
                    "result_image_path": "2026/03/18/530cc5e3c2b34d0b94ef2b9899f0118e.png",
                    "result_image_url": "http://127.0.0.1:8000/outputs/2026/03/18/530cc5e3c2b34d0b94ef2b9899f0118e.png",
                },
            }
        }
    }

