"""Automatic localization cascade: Otsu -> Canny -> optional GrabCut -> Manual."""

from __future__ import annotations

import numpy as np

from .candidates import localize_candidates
from .canny import localize_canny
from .grabcut import refine_grabcut
from .kmeans import localize_kmeans
from .manual import localize_manual
from .otsu import localize_otsu
from .utils import BBox, box_area_ratio
from .watershed import localize_watershed


def is_plausible_bbox(bbox: BBox, shape: tuple[int, int], min_ratio: float = 0.03, max_ratio: float = 0.92) -> bool:
    ratio = box_area_ratio(bbox, shape)
    return min_ratio <= ratio <= max_ratio


def localize(
    img: np.ndarray,
    method: str = "AUTO",
    bbox: BBox | None = None,
    blur_ksize: int = 5,
    morph_kernel: int = 15,
    otsu_threshold: int | None = None,
    use_grabcut_refinement: bool = False,
    click: tuple[int, int] | None = None,
) -> dict:
    """Locate the main object using the requested method or candidate-based AUTO cascade."""
    m = (method or "AUTO").upper()

    if m == "MANUAL" and bbox is not None:
        return localize_manual(img, bbox)
    if m == "OTSU":
        return localize_otsu(img, blur_ksize=blur_ksize, morph_kernel=morph_kernel, manual_threshold=otsu_threshold)
    if m == "CANNY":
        return localize_canny(img, blur_ksize=blur_ksize, morph_kernel=morph_kernel)
    if m == "GRABCUT":
        return refine_grabcut(img, rect=bbox, morph_kernel=max(5, morph_kernel // 2))
    if m == "KMEANS":
        return localize_kmeans(img, morph_kernel=morph_kernel)
    if m == "WATERSHED":
        return localize_watershed(img, morph_kernel=morph_kernel)

    if m in ("AUTO", "CANDIDATES"):
        res = localize_candidates(img, click=click, blur_ksize=blur_ksize, morph_kernel=morph_kernel)
        if (
            res["contour"] is not None
            and res.get("confidence", 0.0) > 0.0
            and is_plausible_bbox(res["bbox"], img.shape[:2], min_ratio=0.03, max_ratio=0.90)
        ):
            res["status"] = "OK"
            res["fallback_used"] = res["method"].startswith("GRABCUT")
            return res

        # No silent fallback to full-image Otsu: ask the user to tap the object
        res["status"] = "NEEDS_TAP"
        res["method"] = "NEEDS_TAP"
        res["fallback_used"] = False
        return res

    # Legacy AUTO cascade: Otsu -> Canny fallback -> optional GrabCut refinement
    otsu_res = localize_otsu(img, blur_ksize=blur_ksize, morph_kernel=morph_kernel, manual_threshold=otsu_threshold)
    chosen = otsu_res
    fallback_used = False

    if otsu_res["contour"] is None or not is_plausible_bbox(otsu_res["bbox"], img.shape[:2]):
        canny_res = localize_canny(img, blur_ksize=blur_ksize, morph_kernel=morph_kernel)
        if canny_res["contour"] is not None and is_plausible_bbox(canny_res["bbox"], img.shape[:2]):
            chosen = canny_res
            fallback_used = True

    if use_grabcut_refinement and chosen["bbox"] is not None:
        gc_res = refine_grabcut(img, rect=chosen["bbox"])
        if gc_res["contour"] is not None and is_plausible_bbox(gc_res["bbox"], img.shape[:2]):
            chosen = {**otsu_res, **gc_res}

    chosen["fallback_used"] = fallback_used
    return chosen
