"""Standalone computer vision package for Lost & Found Smart System v2.

Has no dependency on FastAPI or any web framework so it can be imported
directly in notebooks, scripts, unit tests, and the backend API.
"""

from .pipeline import analyze_image, compare_with_debug, segment_with_debug

__all__ = [
    "analyze_image",
    "segment_with_debug",
    "compare_with_debug",
]
