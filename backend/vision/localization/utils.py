"""Geometry and mask helper utilities for localization."""

from __future__ import annotations

import cv2
import numpy as np

BBox = tuple[int, int, int, int]  # (x, y, w, h)


def ensure_black_background(mask: np.ndarray) -> np.ndarray:
    """Invert binary mask if image borders are predominantly white."""
    border = np.concatenate([mask[0, :], mask[-1, :], mask[:, 0], mask[:, -1]])
    if float(border.mean()) > 127.0:
        return cv2.bitwise_not(mask)
    return mask


def morph_cleanup(mask: np.ndarray, kernel_size: int = 15) -> np.ndarray:
    """Close small holes then open away small noise specks."""
    k = max(3, int(kernel_size) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel)
    return opened


def largest_contour_from_mask(mask: np.ndarray) -> tuple[np.ndarray | None, BBox]:
    """Return the largest external contour and its bounding box (x, y, w, h)."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        h, w = mask.shape[:2]
        return None, (0, 0, w, h)
    c = max(contours, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(c)
    return c, (int(x), int(y), int(w), int(h))


def clean_mask_to_largest_contour(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray | None, BBox]:
    """Keep only the largest external contour filled in the returned mask."""
    c, bbox = largest_contour_from_mask(mask)
    if c is None:
        return np.zeros_like(mask), None, bbox
    clean = np.zeros_like(mask)
    cv2.drawContours(clean, [c], -1, 255, thickness=cv2.FILLED)
    return clean, c, bbox


def mask_from_bbox(shape: tuple[int, int], bbox: BBox) -> tuple[np.ndarray, np.ndarray, BBox]:
    """Build a rectangular mask and contour from a bounding box."""
    h, w = shape[:2]
    x, y, bw, bh = clamp_bbox(bbox, w, h)
    mask = np.zeros((h, w), dtype=np.uint8)
    mask[y : y + bh, x : x + bw] = 255
    contour = np.array([[[x, y]], [[x + bw, y]], [[x + bw, y + bh]], [[x, y + bh]]], dtype=np.int32)
    return mask, contour, (x, y, bw, bh)


def clamp_bbox(bbox: BBox, width: int, height: int) -> BBox:
    """Clamp bounding box to valid image bounds with minimum 2x2 size."""
    x, y, bw, bh = [int(round(v)) for v in bbox]
    x = max(0, min(x, max(0, width - 2)))
    y = max(0, min(y, max(0, height - 2)))
    bw = max(2, min(bw, width - x))
    bh = max(2, min(bh, height - y))
    return (x, y, bw, bh)


def box_area_ratio(bbox: BBox, shape: tuple[int, int]) -> float:
    """Compute bounding box area divided by total image area."""
    h, w = shape[:2]
    total = max(1, h * w)
    _, _, bw, bh = bbox
    return float(bw * bh) / float(total)


def compute_iou(box_a: BBox, box_b: BBox) -> float:
    """Compute Intersection over Union (IoU) between two (x, y, w, h) boxes."""
    ax1, ay1, aw, ah = box_a
    bx1, by1, bw, bh = box_b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh

    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw = max(0, ix2 - ix1)
    ih = max(0, iy2 - iy1)
    inter = iw * ih
    union = aw * ah + bw * bh - inter
    if union <= 0:
        return 0.0
    return float(inter) / float(union)
