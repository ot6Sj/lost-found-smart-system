"""Otsu localization on grayscale and saturation channels fused with bitwise OR."""

from __future__ import annotations

import cv2
import numpy as np

from .utils import (
    BBox,
    clean_mask_to_largest_contour,
    ensure_black_background,
    morph_cleanup,
)


def localize_otsu(
    img: np.ndarray,
    blur_ksize: int = 5,
    morph_kernel: int = 15,
    manual_threshold: int | None = None,
) -> dict:
    """Run Otsu (or manual threshold override for Vision Lab) on gray + saturation."""
    k = max(3, int(blur_ksize) | 1)
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (k, k), 0)
    sat = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 1], (k, k), 0)

    if manual_threshold is not None:
        t_val = int(np.clip(manual_threshold, 1, 254))
        t_gray, mask_gray = cv2.threshold(gray, t_val, 255, cv2.THRESH_BINARY)
        t_sat, mask_sat = cv2.threshold(sat, t_val, 255, cv2.THRESH_BINARY)
    else:
        t_gray, mask_gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        t_sat, mask_sat = cv2.threshold(sat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Ensure each individual mask uses dark background before OR fusion when possible
    mask_gray_norm = ensure_black_background(mask_gray)
    mask_sat_norm = ensure_black_background(mask_sat)

    fused = cv2.bitwise_or(mask_gray_norm, mask_sat_norm)
    fused = ensure_black_background(fused)

    morphed = morph_cleanup(fused, kernel_size=morph_kernel)
    final_mask, contour, bbox = clean_mask_to_largest_contour(morphed)

    return {
        "method": "OTSU",
        "mask": final_mask,
        "contour": contour,
        "bbox": bbox,
        "mask_gray": mask_gray_norm,
        "mask_sat": mask_sat_norm,
        "mask_fused": fused,
        "mask_morphed": morphed,
        "thresholds": {"gray": float(t_gray), "sat": float(t_sat)},
    }
