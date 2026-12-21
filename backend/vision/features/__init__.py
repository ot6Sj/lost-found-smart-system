"""Feature extractors for Lost & Found Smart System v2."""

from .cnn import cosine_similarity, extract_cnn_embedding, is_cnn_available
from .color import extract_color_features, extract_hsv_histogram, extract_lab_moments, extract_palette
from .orb import compute_texture_score, extract_orb, extract_sift
from .phash import compute_dhash, hamming_distance_hex
from .shape import extract_shape_features

__all__ = [
    "compute_dhash",
    "compute_texture_score",
    "cosine_similarity",
    "extract_cnn_embedding",
    "extract_color_features",
    "extract_hsv_histogram",
    "extract_lab_moments",
    "extract_orb",
    "extract_sift",
    "extract_palette",
    "extract_shape_features",
    "hamming_distance_hex",
    "is_cnn_available",
]
