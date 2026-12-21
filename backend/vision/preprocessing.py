"""Image preprocessing: resize, gray-world white balance, denoise, CLAHE."""

from __future__ import annotations

import cv2
import numpy as np


def resize_max_side(img: np.ndarray, max_side: int = 800) -> np.ndarray:
    """Resize image so its longest side is at most max_side pixels."""
    h, w = img.shape[:2]
    longest = max(h, w)
    if longest <= max_side:
        return img.copy()
    scale = max_side / float(longest)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)


def gray_world_white_balance(img: np.ndarray) -> np.ndarray:
    """Apply gray-world white balance to reduce yellow/blue lighting cast."""
    if img.ndim != 3 or img.shape[2] != 3:
        return img.copy()
    result = img.astype(np.float32)
    channel_means = result.mean(axis=(0, 1))
    gray_mean = float(channel_means.mean())
    if gray_mean < 1e-6:
        return img.copy()
    for c in range(3):
        c_mean = max(float(channel_means[c]), 1.0)
        scale = np.clip(gray_mean / c_mean, 0.5, 2.0)
        result[:, :, c] = np.clip(result[:, :, c] * scale, 0, 255)
    return result.astype(np.uint8)


def gaussian_denoise(img: np.ndarray, ksize: int = 5) -> np.ndarray:
    """Apply Gaussian blur with an odd kernel size."""
    k = max(3, ksize | 1)
    return cv2.GaussianBlur(img, (k, k), 0)


def median_denoise(img: np.ndarray, ksize: int = 5) -> np.ndarray:
    """Apply median blur with an odd kernel size (good comparison for Vision Lab)."""
    k = max(3, ksize | 1)
    return cv2.medianBlur(img, k)


def apply_clahe_gray(img: np.ndarray, clip_limit: float = 2.0, grid: int = 8) -> np.ndarray:
    """Apply CLAHE on the L channel of Lab space and return enhanced grayscale for ORB.

    Never used for color feature extraction (would distort hues).
    """
    if img.ndim == 2:
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(grid, grid))
        return clahe.apply(img)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(grid, grid))
    l_enhanced = clahe.apply(l_ch)
    merged = cv2.merge([l_enhanced, a_ch, b_ch])
    bgr_enhanced = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
    return cv2.cvtColor(bgr_enhanced, cv2.COLOR_BGR2GRAY)


def preprocess(
    img: np.ndarray,
    max_side: int = 800,
    white_balance: bool = True,
    blur_ksize: int = 5,
) -> dict[str, np.ndarray]:
    """Run full preprocessing stage and return intermediate images."""
    resized = resize_max_side(img, max_side=max_side)
    balanced = gray_world_white_balance(resized) if white_balance else resized.copy()
    gray = cv2.cvtColor(balanced, cv2.COLOR_BGR2GRAY)
    saturation = cv2.cvtColor(balanced, cv2.COLOR_BGR2HSV)[..., 1]
    gray_gauss = gaussian_denoise(gray, ksize=blur_ksize)
    gray_median = median_denoise(gray, ksize=blur_ksize)
    sat_gauss = gaussian_denoise(saturation, ksize=blur_ksize)
    clahe_gray = apply_clahe_gray(balanced)

    return {
        "resized": resized,
        "balanced": balanced,
        "gray": gray,
        "saturation": saturation,
        "gray_gauss": gray_gauss,
        "gray_median": gray_median,
        "sat_gauss": sat_gauss,
        "clahe_gray": clahe_gray,
    }
