"""Image quality assessment: blur (Laplacian variance), brightness, resolution."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import cv2
import numpy as np


@dataclass
class QualityReport:
    width: int
    height: int
    laplacian_variance: float
    mean_brightness: float
    is_blurry: bool
    is_too_dark: bool
    is_too_bright: bool
    is_too_small: bool
    is_acceptable: bool
    warnings: list[str]
    blur_threshold: float = 80.0

    def to_dict(self) -> dict:
        return asdict(self)


def assess_quality(
    img: np.ndarray,
    blur_threshold: float = 80.0,
    dark_threshold: float = 45.0,
    bright_threshold: float = 225.0,
    min_side: int = 200,
) -> QualityReport:
    """Evaluate image suitability before localization and feature extraction."""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img

    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())

    is_blurry = lap_var < blur_threshold
    is_too_dark = brightness < dark_threshold
    is_too_bright = brightness > bright_threshold
    is_too_small = min(w, h) < min_side

    warnings: list[str] = []
    if is_blurry:
        warnings.append("Image floue : essayez de stabiliser l'appareil.")
    if is_too_dark:
        warnings.append("Image trop sombre : améliorez l'éclairage.")
    if is_too_bright:
        warnings.append("Image surexposée : évitez les reflets directs.")
    if is_too_small:
        warnings.append(f"Résolution faible ({w}x{h}) : minimum recommandé {min_side}px.")

    is_acceptable = not (is_blurry or is_too_dark or is_too_bright or is_too_small)
    return QualityReport(
        width=w,
        height=h,
        laplacian_variance=round(lap_var, 2),
        mean_brightness=round(brightness, 2),
        is_blurry=is_blurry,
        is_too_dark=is_too_dark,
        is_too_bright=is_too_bright,
        is_too_small=is_too_small,
        is_acceptable=is_acceptable,
        warnings=warnings,
        blur_threshold=blur_threshold,
    )
