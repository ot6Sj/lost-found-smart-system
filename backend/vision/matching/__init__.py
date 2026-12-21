"""Matching, filtering, and ranking utilities."""

from .filters import CATEGORY_FAMILIES, date_compatible, is_valid_candidate, same_category_family
from .ranking import classify_score, combine_scores, compute_date_score, compute_location_score, compute_top1_margin
from .similarity import (
    color_similarity,
    histogram_intersection,
    lab_moments_similarity,
    match_orb_ransac,
    shape_similarity,
)

__all__ = [
    "CATEGORY_FAMILIES",
    "classify_score",
    "color_similarity",
    "combine_scores",
    "compute_date_score",
    "compute_location_score",
    "compute_top1_margin",
    "date_compatible",
    "histogram_intersection",
    "is_valid_candidate",
    "lab_moments_similarity",
    "match_orb_ransac",
    "same_category_family",
    "shape_similarity",
]
