from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import numpy as np
from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError


@dataclass(slots=True)
class LoadedImage:
    filename: str
    rgb: np.ndarray
    bgr: np.ndarray
    width: int
    height: int
    content_type: str


def sanitize_filename(filename: str | None, fallback: str) -> str:
    candidate = Path(filename or fallback).name.strip()
    return candidate or fallback


async def load_upload_image(upload: UploadFile, max_size_mb: float) -> LoadedImage:
    raw = await upload.read()
    filename = sanitize_filename(upload.filename, "image.jpg")
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{filename} is empty.",
        )
    if len(raw) > max_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"{filename} exceeds the {max_size_mb} MB size limit.",
        )

    try:
        pil_image = Image.open(BytesIO(raw))
        pil_image = ImageOps.exif_transpose(pil_image).convert("RGB")
    except UnidentifiedImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{filename} is not a valid image file.",
        ) from exc

    rgb = np.asarray(pil_image, dtype=np.uint8)
    return LoadedImage(
        filename=filename,
        rgb=rgb,
        bgr=rgb[:, :, ::-1].copy(),
        width=pil_image.width,
        height=pil_image.height,
        content_type=upload.content_type or "application/octet-stream",
    )

