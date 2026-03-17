from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="ArcFace Face Similarity Service", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")

    model_name: str = Field(default="buffalo_l", alias="MODEL_NAME")
    model_root: Path = Field(default=Path("./models"), alias="MODEL_ROOT")
    output_dir: Path = Field(default=Path("./outputs"), alias="OUTPUT_DIR")
    output_url_path: str = Field(default="/outputs", alias="OUTPUT_URL_PATH")
    execution_providers: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["CPUExecutionProvider"],
        alias="EXECUTION_PROVIDERS",
    )
    warmup_on_startup: bool = Field(default=True, alias="WARMUP_ON_STARTUP")

    default_similarity_threshold: float = Field(
        default=0.35,
        alias="DEFAULT_SIMILARITY_THRESHOLD",
    )
    detection_threshold: float = Field(default=0.5, alias="DETECTION_THRESHOLD")
    detection_width: int = Field(default=640, alias="DETECTION_WIDTH")
    detection_height: int = Field(default=640, alias="DETECTION_HEIGHT")

    max_reference_images: int = Field(default=10, alias="MAX_REFERENCE_IMAGES")
    max_image_size_mb: float = Field(default=10.0, alias="MAX_IMAGE_SIZE_MB")
    max_faces_per_image: int = Field(default=5, alias="MAX_FACES_PER_IMAGE")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
    )

    @field_validator("execution_providers", mode="before")
    @classmethod
    def _parse_execution_providers(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, list):
            return [item.strip() for item in value if item.strip()]
        if not value:
            return ["CPUExecutionProvider"]
        return [item.strip() for item in str(value).split(",") if item.strip()]

    @field_validator("default_similarity_threshold", "detection_threshold")
    @classmethod
    def _validate_thresholds(cls, value: float) -> float:
        if not -1.0 <= value <= 1.0:
            raise ValueError("threshold must be between -1.0 and 1.0")
        return value

    @property
    def detection_size(self) -> tuple[int, int]:
        return (self.detection_width, self.detection_height)

    def ensure_directories(self) -> None:
        self.model_root.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
