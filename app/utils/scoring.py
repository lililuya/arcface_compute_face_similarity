from __future__ import annotations

import math
from typing import Iterable


def cosine_to_percentage(cosine_similarity: float) -> float:
    scaled = (cosine_similarity + 1.0) / 2.0
    return round(max(0.0, min(1.0, scaled)) * 100.0, 2)


def mean_value(values: Iterable[float]) -> float:
    numbers = list(values)
    if not numbers:
        raise ValueError("values must not be empty")
    return math.fsum(numbers) / len(numbers)
