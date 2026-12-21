"""K-means segmentation in CIE Lab color space (used for Vision Lab comparison)."""

from __future__ import annotations

import cv2
import numpy as np

from .utils import clean_mask_to_largest_contour, ensure_black_background, morph_cleanup


def localize_kmeans(img: np.ndarray, k: int = 2, morph_kernel: int = 11) -> dict:
    """Segment foreground from background using K-means clustering in Lab space."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    pixels = lab.reshape((-1, 3)).astype(np.float32)

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, _ = cv2.kmeans(pixels, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    label_map = labels.reshape(img.shape[:2])

    # Identify background label as the dominant label along the image border
    border = np.concatenate(
        [label_map[0, :], label_map[-1, :], label_map[:, 0], label_map[:, -1]]
    )
    values, counts = np.unique(border, return_counts=True)
    bg_label = int(values[np.argmax(counts)])

    mask = np.where(label_map != bg_label, 255, 0).astype(np.uint8)
    mask = ensure_black_background(mask)
    morphed = morph_cleanup(mask, kernel_size=morph_kernel)
    final_mask, contour, bbox = clean_mask_to_largest_contour(morphed)

    return {
        "method": "KMEANS",
        "mask": final_mask,
        "contour": contour,
        "bbox": bbox,
        "mask_raw": mask,
        "mask_morphed": morphed,
    }
