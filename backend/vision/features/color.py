"""Color features extracted strictly on the object mask.

Includes:
- Masked HSV histogram: 12 hue x 3 saturation bins (36) + 3 achromatic bins (black, gray, white)
- CIE Lab color moments (mean and std per channel)
- K-means 3 dominant colors (hex + RGB + proportion)
"""

from __future__ import annotations

import cv2
import numpy as np


def _normalize_mask(img: np.ndarray, mask: np.ndarray | None) -> np.ndarray:
    if mask is None:
        return np.full(img.shape[:2], 255, dtype=np.uint8)
    if mask.dtype != np.uint8:
        mask = mask.astype(np.uint8)
    return np.where(mask > 0, 255, 0).astype(np.uint8)


def extract_hsv_histogram(img: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    """Compute normalized 39-bin HSV histogram (36 chromatic + 3 achromatic)."""
    m = _normalize_mask(img, mask)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    s_ch = hsv[..., 1]
    v_ch = hsv[..., 2]

    # Chromatic pixels: saturation >= 35
    chromatic_mask = np.where((m > 0) & (s_ch >= 35), 255, 0).astype(np.uint8)
    hist_chrom = cv2.calcHist([hsv], [0, 1], chromatic_mask, [12, 3], [0, 180, 35, 256]).flatten()

    # Achromatic pixels: saturation < 35 -> split into black / gray / white by V
    achrom_base = (m > 0) & (s_ch < 35)
    black = float(np.count_nonzero(achrom_base & (v_ch < 70)))
    gray = float(np.count_nonzero(achrom_base & (v_ch >= 70) & (v_ch < 190)))
    white = float(np.count_nonzero(achrom_base & (v_ch >= 190)))
    hist_achrom = np.array([black, gray, white], dtype=np.float32)

    hist = np.concatenate([hist_chrom.astype(np.float32), hist_achrom])
    total = float(hist.sum())
    if total > 0:
        hist = hist / total
    return hist


def extract_lab_moments(img: np.ndarray, mask: np.ndarray | None = None) -> list[float]:
    """Compute mean and standard deviation in CIE Lab space over masked pixels."""
    m = _normalize_mask(img, mask)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    pixels = lab[m > 0]
    if pixels.size == 0:
        pixels = lab.reshape(-1, 3)
    means = pixels.mean(axis=0)
    stds = pixels.std(axis=0)
    return [round(float(v), 3) for v in np.concatenate([means, stds])]


def extract_palette(img: np.ndarray, mask: np.ndarray | None = None, k: int = 3) -> list[dict]:
    """Extract k dominant colors on masked pixels using K-means in CIE Lab space."""
    m = _normalize_mask(img, mask)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    pixels = lab[m > 0]
    if len(pixels) < k:
        pixels = lab.reshape(-1, 3)

    # Subsample for speed when mask is large
    if len(pixels) > 8000:
        step = max(1, len(pixels) // 8000)
        pixels = pixels[::step]

    data = pixels.astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(data, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)

    counts = np.bincount(labels.flatten(), minlength=k).astype(np.float32)
    total = float(counts.sum()) or 1.0

    # Convert Lab centers back to BGR -> RGB -> Hex
    centers_lab = np.uint8(np.clip(centers, 0, 255)).reshape(1, k, 3)
    centers_bgr = cv2.cvtColor(centers_lab, cv2.COLOR_LAB2BGR).reshape(k, 3)

    palette = []
    for idx in np.argsort(-counts):
        b, g, r = [int(v) for v in centers_bgr[idx]]
        palette.append(
            {
                "hex": f"#{r:02x}{g:02x}{b:02x}",
                "rgb": [r, g, b],
                "share": round(float(counts[idx] / total), 3),
            }
        )
    return palette


def extract_color_features(img: np.ndarray, mask: np.ndarray | None = None) -> dict:
    """Return full color descriptor dictionary."""
    return {
        "hsv_hist": [round(float(v), 6) for v in extract_hsv_histogram(img, mask)],
        "lab_moments": extract_lab_moments(img, mask),
        "palette": extract_palette(img, mask, k=3),
    }
