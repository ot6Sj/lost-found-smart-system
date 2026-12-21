"""Watershed + distance transform localization (P2 multi-object separation)."""

from __future__ import annotations

import cv2
import numpy as np

from .otsu import localize_otsu
from .utils import clean_mask_to_largest_contour


def localize_watershed(img: np.ndarray, morph_kernel: int = 11) -> dict:
    """Separate foreground objects using distance transform and watershed."""
    otsu = localize_otsu(img, morph_kernel=morph_kernel)
    thresh = otsu["mask_morphed"]

    kernel = np.ones((3, 3), np.uint8)
    sure_bg = cv2.dilate(thresh, kernel, iterations=3)

    dist = cv2.distanceTransform(thresh, cv2.DIST_L2, 5)
    max_dist = float(dist.max()) if dist.size else 0.0
    if max_dist <= 0:
        return {
            "method": "WATERSHED",
            "mask": thresh,
            "contour": otsu["contour"],
            "bbox": otsu["bbox"],
            "mask_morphed": thresh,
        }

    _, sure_fg = cv2.threshold(dist, 0.45 * max_dist, 255, 0)
    sure_fg = np.uint8(sure_fg)
    unknown = cv2.subtract(sure_bg, sure_fg)

    num_labels, markers = cv2.connectedComponents(sure_fg)
    markers = markers + 1
    markers[unknown == 255] = 0

    ws_img = img.copy()
    markers = cv2.watershed(ws_img, markers)

    # Combine all detected foreground regions (markers > 1)
    mask = np.where(markers > 1, 255, 0).astype(np.uint8)
    final_mask, contour, bbox = clean_mask_to_largest_contour(mask)

    return {
        "method": "WATERSHED",
        "mask": final_mask,
        "contour": contour,
        "bbox": bbox,
        "mask_morphed": mask,
        "num_regions": max(0, int(num_labels - 1)),
    }
