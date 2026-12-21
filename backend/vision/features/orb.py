"""Local keypoint & descriptor extraction on the cropped, upscaled object mask.

- Crops to the object's bounding box and upscales to ~400 px for small/distant objects.
- Applies CLAHE on the grayscale crop (never used for color).
- Erodes the mask before detection so keypoints never sit on the artificial cutout edge.
- Keeps the top 300 strongest keypoints by response, then computes descriptors.
- Provides separate extract_orb (binary) and extract_sift (float) so pairs never mix types.
"""

from __future__ import annotations

import cv2
import numpy as np


def _crop_and_upscale(
    gray: np.ndarray,
    mask: np.ndarray | None,
    bbox: tuple[int, int, int, int] | None,
    target_size: int = 400,
) -> tuple[np.ndarray, np.ndarray | None, int, int, float]:
    h, w = gray.shape[:2]
    if bbox is not None:
        x, y, bw, bh = bbox
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(w, int(x + bw))
        y1 = min(h, int(y + bh))
        if x1 > x0 + 4 and y1 > y0 + 4:
            crop_g = gray[y0:y1, x0:x1]
            crop_m = mask[y0:y1, x0:x1] if mask is not None else None
        else:
            x0, y0 = 0, 0
            crop_g, crop_m = gray, mask
    else:
        x0, y0 = 0, 0
        crop_g, crop_m = gray, mask

    ch, cw = crop_g.shape[:2]
    longest = max(ch, cw)
    scale = 1.0
    if longest > 0 and longest < target_size:
        scale = target_size / float(longest)
        new_w = max(1, int(round(cw * scale)))
        new_h = max(1, int(round(ch * scale)))
        crop_g = cv2.resize(crop_g, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        if crop_m is not None:
            crop_m = cv2.resize(crop_m, (new_w, new_h), interpolation=cv2.INTER_NEAREST)

    return crop_g, crop_m, x0, y0, scale


def _erode_interior_mask(mask: np.ndarray | None) -> np.ndarray | None:
    """Erode mask so keypoint patches stay inside the object and ignore the cutout border."""
    if mask is None:
        return None
    min_dim = min(mask.shape[:2])
    k = min(31, max(7, (min_dim // 8) | 1))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    eroded = cv2.erode(mask, kernel)
    if np.count_nonzero(eroded) < 50:
        eroded = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return eroded if np.count_nonzero(eroded) > 0 else mask


def _remap_keypoints(
    keypoints: list[cv2.KeyPoint], x0: int, y0: int, scale: float
) -> list[cv2.KeyPoint]:
    remapped: list[cv2.KeyPoint] = []
    inv = 1.0 / scale if scale > 0 else 1.0
    for kp in keypoints:
        remapped.append(
            cv2.KeyPoint(
                x=float(x0 + kp.pt[0] * inv),
                y=float(y0 + kp.pt[1] * inv),
                size=float(kp.size * inv),
                angle=float(kp.angle),
                response=float(kp.response),
                octave=int(kp.octave),
                class_id=int(kp.class_id),
            )
        )
    return remapped


def compute_texture_score(gray_crop_400: np.ndarray, inner_mask: np.ndarray | None) -> float:
    """Fraction of the interior object surface with visible Laplacian detail (pre-CLAHE)."""
    if gray_crop_400.size == 0:
        return 0.0
    lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(gray_crop_400, (3, 3), 0), cv2.CV_32F))
    if inner_mask is not None and np.count_nonzero(inner_mask) > 0:
        return float((lap[inner_mask > 0] > 12).mean())
    return float((lap > 12).mean())


def _serialize_kp_des(
    descriptor_type: str,
    keypoints: list[cv2.KeyPoint],
    descriptors: np.ndarray | None,
    raw_count: int | None = None,
    texture_score: float = 0.0,
) -> dict:
    kp_serialized = [
        {
            "pt": [round(float(kp.pt[0]), 2), round(float(kp.pt[1]), 2)],
            "size": round(float(kp.size), 2),
            "angle": round(float(kp.angle), 2),
        }
        for kp in keypoints
    ]
    des_list = descriptors.tolist() if descriptors is not None else []
    return {
        "descriptor_type": descriptor_type,
        "keypoints": keypoints,
        "descriptors": descriptors,
        "keypoints_json": kp_serialized,
        "descriptors_json": des_list,
        "count": len(keypoints),
        "raw_count": raw_count if raw_count is not None else len(keypoints),
        "texture_score": round(float(texture_score), 4),
    }


def extract_orb(
    clahe_gray: np.ndarray,
    mask: np.ndarray | None = None,
    nfeatures: int = 1000,
    fast_threshold: int = 16,
    max_keypoints: int = 300,
    bbox: tuple[int, int, int, int] | None = None,
    target_size: int = 400,
    raw_gray: np.ndarray | None = None,
) -> dict:
    """Detect ORB keypoints inside the eroded mask (single CLAHE), record raw_count & texture_score."""
    m = np.where(mask > 0, 255, 0).astype(np.uint8) if mask is not None else None
    crop_g, crop_m, x0, y0, scale = _crop_and_upscale(clahe_gray, m, bbox, target_size=target_size)
    inner_m = _erode_interior_mask(crop_m)

    if raw_gray is not None:
        raw_crop, _, _, _, _ = _crop_and_upscale(raw_gray, m, bbox, target_size=target_size)
    else:
        raw_crop = crop_g
    tex_score = compute_texture_score(raw_crop, inner_m)

    orb = cv2.ORB_create(nfeatures=nfeatures, fastThreshold=fast_threshold)
    kp = list(orb.detect(crop_g, inner_m) or [])
    raw_count = len(kp)
    kp = sorted(kp, key=lambda k: -k.response)[:max_keypoints]
    keypoints, descriptors = orb.compute(crop_g, kp)
    keypoints = _remap_keypoints(list(keypoints) if keypoints else [], x0, y0, scale)
    return _serialize_kp_des("ORB", keypoints, descriptors, raw_count=raw_count, texture_score=tex_score)


def extract_sift(
    clahe_gray: np.ndarray,
    mask: np.ndarray | None = None,
    max_keypoints: int = 300,
    bbox: tuple[int, int, int, int] | None = None,
    target_size: int = 400,
    raw_gray: np.ndarray | None = None,
) -> dict:
    """Detect SIFT keypoints inside the eroded mask (single CLAHE), record raw_count & texture_score."""
    if not hasattr(cv2, "SIFT_create"):
        return _serialize_kp_des("SIFT", [], None, raw_count=0, texture_score=0.0)

    m = np.where(mask > 0, 255, 0).astype(np.uint8) if mask is not None else None
    crop_g, crop_m, x0, y0, scale = _crop_and_upscale(clahe_gray, m, bbox, target_size=target_size)
    inner_m = _erode_interior_mask(crop_m)

    if raw_gray is not None:
        raw_crop, _, _, _, _ = _crop_and_upscale(raw_gray, m, bbox, target_size=target_size)
    else:
        raw_crop = crop_g
    tex_score = compute_texture_score(raw_crop, inner_m)

    sift = cv2.SIFT_create(nfeatures=max_keypoints)
    kp = list(sift.detect(crop_g, inner_m) or [])
    raw_count = len(kp)
    kp = sorted(kp, key=lambda k: -k.response)[:max_keypoints]
    keypoints, descriptors = sift.compute(crop_g, kp)
    keypoints = _remap_keypoints(list(keypoints) if keypoints else [], x0, y0, scale)
    return _serialize_kp_des("SIFT", keypoints, descriptors, raw_count=raw_count, texture_score=tex_score)
