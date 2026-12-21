"""Shape features computed from the object contour: aspect ratio, extent, solidity, vertices, Hu moments."""

from __future__ import annotations

import math
import cv2
import numpy as np


def _log_hu_moments(moments: dict) -> list[float]:
    raw_hu = cv2.HuMoments(moments).flatten()
    result: list[float] = []
    for h in raw_hu:
        val = float(h)
        if abs(val) < 1e-12:
            result.append(0.0)
        else:
            result.append(round(-math.copysign(1.0, val) * math.log10(abs(val)), 4))
    return result


def extract_shape_features(contour: np.ndarray | None, mask: np.ndarray | None = None) -> dict:
    """Extract geometric shape descriptors invariant to rotation/scale where applicable."""
    if contour is None and mask is not None:
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if cnts:
            contour = max(cnts, key=cv2.contourArea)

    if contour is None or len(contour) < 3:
        return {
            "aspect_ratio": 1.0,
            "extent": 0.0,
            "solidity": 0.0,
            "vertices": 0,
            "hu_moments": [0.0] * 7,
            "area": 0.0,
        }

    area = float(cv2.contourArea(contour))
    _, _, bw, bh = cv2.boundingRect(contour)
    bbox_area = max(1.0, float(bw * bh))
    extent = area / bbox_area

    (_, _), (rw, rh), _ = cv2.minAreaRect(contour)
    short_side = max(1e-3, min(float(rw), float(rh)))
    long_side = max(1e-3, max(float(rw), float(rh)))
    aspect_ratio = long_side / short_side

    hull = cv2.convexHull(contour)
    hull_area = max(1.0, float(cv2.contourArea(hull)))
    solidity = area / hull_area

    peri = cv2.arcLength(contour, True)
    approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
    vertices = int(len(approx))

    moments = cv2.moments(contour)
    hu = _log_hu_moments(moments)

    return {
        "aspect_ratio": round(aspect_ratio, 4),
        "extent": round(extent, 4),
        "solidity": round(solidity, 4),
        "vertices": vertices,
        "hu_moments": hu,
        "area": round(area, 1),
    }
