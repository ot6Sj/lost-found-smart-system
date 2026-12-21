"""Canny edge-based localization fallback when Otsu fails."""

from __future__ import annotations

import cv2
import numpy as np

from .utils import clean_mask_to_largest_contour, morph_cleanup


def localize_canny(
    img: np.ndarray,
    blur_ksize: int = 5,
    morph_kernel: int = 15,
    low_threshold: int = 50,
    high_threshold: int = 150,
) -> dict:
    """Detect edges with Canny, close gaps, and extract the largest filled contour."""
    k = max(3, int(blur_ksize) | 1)
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (k, k), 0)
    edges = cv2.Canny(gray, low_threshold, high_threshold)

    dilate_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    dilated = cv2.dilate(edges, dilate_kernel, iterations=2)
    close_k = max(3, int(morph_kernel) | 1)
    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k))
    closed = cv2.morphologyEx(dilated, cv2.MORPH_CLOSE, close_kernel)

    # Fill external contours to turn edge loops into solid masks before opening
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(edges)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        cv2.drawContours(filled, [largest], -1, 255, thickness=cv2.FILLED)

    morphed = morph_cleanup(filled, kernel_size=max(5, close_k // 2))
    final_mask, contour, bbox = clean_mask_to_largest_contour(morphed)
    return {
        "method": "CANNY",
        "mask": final_mask,
        "contour": contour,
        "bbox": bbox,
        "edges": edges,
        "mask_morphed": morphed,
    }
