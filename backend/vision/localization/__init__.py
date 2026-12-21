"""Localization methods for Lost & Found Smart System v2."""

from .auto import localize
from .candidates import localize_candidates, render_candidates_montage
from .canny import localize_canny
from .grabcut import refine_grabcut
from .kmeans import localize_kmeans
from .manual import localize_manual
from .otsu import localize_otsu
from .utils import BBox, box_area_ratio, clamp_bbox, compute_iou
from .watershed import localize_watershed

__all__ = [
    "BBox",
    "box_area_ratio",
    "clamp_bbox",
    "compute_iou",
    "localize",
    "localize_candidates",
    "localize_canny",
    "localize_kmeans",
    "localize_manual",
    "localize_otsu",
    "localize_watershed",
    "refine_grabcut",
    "render_candidates_montage",
]
