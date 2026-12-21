"""GrabCut localization refinement initialized from an initial bounding box."""

from __future__ import annotations

import cv2
import numpy as np

from .otsu import localize_otsu
from .utils import BBox, clamp_bbox, clean_mask_to_largest_contour, morph_cleanup


def refine_grabcut(
    img: np.ndarray,
    rect: BBox | None = None,
    iterations: int = 5,
    morph_kernel: int = 9,
) -> dict:
    """Refine object mask using GrabCut initialized with rect (or Otsu bbox if omitted)."""
    h, w = img.shape[:2]
    if rect is None:
        init = localize_otsu(img)
        rect = init["bbox"]

    x, y, bw, bh = clamp_bbox(rect, w, h)
    # GrabCut requires rectangle strictly smaller than image or valid interior
    if bw >= w - 2 and bh >= h - 2:
        margin_x = max(2, int(w * 0.05))
        margin_y = max(2, int(h * 0.05))
        x, y, bw, bh = margin_x, margin_y, w - 2 * margin_x, h - 2 * margin_y

    gc_mask = np.zeros((h, w), dtype=np.uint8)
    bgd_model = np.zeros((1, 65), dtype=np.float64)
    fgd_model = np.zeros((1, 65), dtype=np.float64)

    cv2.grabCut(img, gc_mask, (x, y, bw, bh), bgd_model, fgd_model, iterations, cv2.GC_INIT_WITH_RECT)
    fg = np.where((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    morphed = morph_cleanup(fg, kernel_size=morph_kernel)
    final_mask, contour, bbox = clean_mask_to_largest_contour(morphed)

    return {
        "method": "GRABCUT",
        "mask": final_mask,
        "contour": contour,
        "bbox": bbox,
        "init_bbox": (x, y, bw, bh),
        "mask_morphed": morphed,
    }
