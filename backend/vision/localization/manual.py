"""Manual bounding box localization."""

from __future__ import annotations

import numpy as np

from .utils import BBox, mask_from_bbox


def localize_manual(img: np.ndarray, bbox: BBox) -> dict:
    """Create a mask strictly from a user-provided bounding box."""
    mask, contour, clamped = mask_from_bbox(img.shape[:2], bbox)
    return {
        "method": "MANUAL",
        "mask": mask,
        "contour": contour,
        "bbox": clamped,
        "mask_morphed": mask,
    }
