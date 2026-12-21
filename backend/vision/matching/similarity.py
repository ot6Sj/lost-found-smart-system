"""Similarity metrics: color (soft hue binning + Lab), shape, and 4-DOF similarity RANSAC."""

from __future__ import annotations

import cv2
import numpy as np


def _soft_hue_histogram(hist: np.ndarray) -> np.ndarray:
    """Smooth the 36 chromatic bins (12 hues x 3 saturations) across neighboring hues."""
    if hist.size != 39:
        return hist
    chrom = hist[:36].reshape(12, 3)
    smoothed = 0.70 * chrom + 0.15 * np.roll(chrom, 1, axis=0) + 0.15 * np.roll(chrom, -1, axis=0)
    out = np.concatenate([smoothed.flatten(), hist[36:]])
    total = float(out.sum())
    return out / total if total > 0 else out


def histogram_intersection(hist_a: list[float] | np.ndarray, hist_b: list[float] | np.ndarray) -> float:
    """Compute soft-binned intersection between two normalized histograms (0 to 1)."""
    a = np.asarray(hist_a, dtype=np.float32)
    b = np.asarray(hist_b, dtype=np.float32)
    if a.size == 0 or b.size == 0 or a.size != b.size:
        return 0.0
    a_soft = _soft_hue_histogram(a)
    b_soft = _soft_hue_histogram(b)
    return float(np.clip(np.minimum(a_soft, b_soft).sum(), 0.0, 1.0))


def lab_moments_similarity(moments_a: list[float], moments_b: list[float]) -> float:
    """Convert distance between CIE Lab mean/std vectors to a [0, 1] similarity score."""
    if not moments_a or not moments_b or len(moments_a) != len(moments_b):
        return 0.0
    a = np.asarray(moments_a, dtype=np.float32)
    b = np.asarray(moments_b, dtype=np.float32)
    dist = float(np.linalg.norm(a - b))
    return float(np.clip(1.0 - dist / 180.0, 0.0, 1.0))


def color_similarity(color_a: dict, color_b: dict) -> float:
    """0.6 * soft-binned HSV histogram intersection + 0.4 * Lab moments proximity."""
    h_sim = histogram_intersection(color_a.get("hsv_hist", []), color_b.get("hsv_hist", []))
    l_sim = lab_moments_similarity(color_a.get("lab_moments", []), color_b.get("lab_moments", []))
    return float(np.clip(0.6 * h_sim + 0.4 * l_sim, 0.0, 1.0))


def shape_similarity(shape_a: dict, shape_b: dict) -> float:
    """Combine proximity of aspect ratio, extent, solidity, and log Hu moments."""
    if not shape_a or not shape_b:
        return 0.0

    ar_a = max(1e-3, float(shape_a.get("aspect_ratio", 1.0)))
    ar_b = max(1e-3, float(shape_b.get("aspect_ratio", 1.0)))
    ar_sim = min(ar_a, ar_b) / max(ar_a, ar_b)

    ext_sim = max(0.0, 1.0 - abs(float(shape_a.get("extent", 0.0)) - float(shape_b.get("extent", 0.0))))
    sol_sim = max(0.0, 1.0 - abs(float(shape_a.get("solidity", 0.0)) - float(shape_b.get("solidity", 0.0))))

    hu_a = np.asarray(shape_a.get("hu_moments", [0.0] * 7), dtype=np.float32)
    hu_b = np.asarray(shape_b.get("hu_moments", [0.0] * 7), dtype=np.float32)
    if hu_a.size == hu_b.size and hu_a.size > 0:
        hu_dist = float(np.linalg.norm(hu_a - hu_b))
        hu_sim = float(np.clip(1.0 - hu_dist / 12.0, 0.0, 1.0))
    else:
        hu_sim = 0.0

    return float(np.clip(0.30 * ar_sim + 0.20 * ext_sim + 0.25 * sol_sim + 0.25 * hu_sim, 0.0, 1.0))


def _deserialize_kp_des(orb_data: dict) -> tuple[list[tuple[float, float]], np.ndarray | None, str]:
    if "keypoints" in orb_data and orb_data["keypoints"] and not isinstance(orb_data["keypoints"][0], dict):
        pts = [(float(kp.pt[0]), float(kp.pt[1])) for kp in orb_data["keypoints"]]
    else:
        pts = [tuple(kp["pt"]) for kp in orb_data.get("keypoints_json", [])]

    desc_type = orb_data.get("descriptor_type", "ORB")
    dtype = np.float32 if desc_type == "SIFT" else np.uint8

    des = orb_data.get("descriptors")
    if des is None:
        raw = orb_data.get("descriptors_json", [])
        des = np.asarray(raw, dtype=dtype) if raw else None
    elif not isinstance(des, np.ndarray):
        des = np.asarray(des, dtype=dtype)
    if des is not None and des.dtype != dtype:
        des = des.astype(dtype)
    return pts, des, desc_type


def match_orb_ransac(
    orb_a: dict,
    orb_b: dict,
    ratio: float = 0.75,
    ransac_thresh: float = 4.0,
    min_good_for_transform: int = 4,
    cell_size: int = 16,
    evidence_norm: float = 10.0,
) -> dict:
    """Match ORB/SIFT descriptors with ratio test and 4-DOF similarity RANSAC.

    Counts distinct 16 px spatial cells holding an inlier rather than raw clustered points.
    Optionally computes homography for outline projection when >= 8 inliers exist.
    """
    pts_a, des_a, type_a = _deserialize_kp_des(orb_a)
    pts_b, des_b, type_b = _deserialize_kp_des(orb_b)

    result = {
        "kp_count_a": len(pts_a),
        "kp_count_b": len(pts_b),
        "good_matches": [],
        "inlier_mask": [],
        "n_good": 0,
        "n_inliers": 0,
        "n_distinct_areas": 0,
        "homography": None,
        "score": 0.0,
    }

    if des_a is None or des_b is None or len(des_a) < 2 or len(des_b) < 2:
        return result
    if type_a != type_b or des_a.shape[1] != des_b.shape[1]:
        return result

    norm_type = cv2.NORM_L2 if type_a == "SIFT" else cv2.NORM_HAMMING
    bf = cv2.BFMatcher(norm_type)
    raw_pairs = bf.knnMatch(des_a, des_b, k=2)
    good = [m for pair in raw_pairs if len(pair) == 2 for m, n in [pair] if m.distance < ratio * n.distance]

    result["n_good"] = len(good)
    result["good_matches"] = [
        {"queryIdx": int(m.queryIdx), "trainIdx": int(m.trainIdx), "distance": float(m.distance)}
        for m in good
    ]

    if len(good) >= min_good_for_transform:
        src = np.float32([pts_a[m.queryIdx] for m in good]).reshape(-1, 1, 2)
        dst = np.float32([pts_b[m.trainIdx] for m in good]).reshape(-1, 1, 2)
        M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=4.0)
        if M is not None and inl is not None:
            inl_bool = inl.ravel().astype(bool)
            cells = {(int(x // cell_size), int(y // cell_size)) for x, y in src.reshape(-1, 2)[inl_bool]}
            scale = float(np.hypot(M[0, 0], M[1, 0]))
            n_inliers = int(inl_bool.sum())
            evidence = len(cells)

            # Guard against 2-point noise fits: require >=4 inliers, >=3 distinct 16px cells, plausible scale
            if n_inliers >= 4 and evidence >= 3 and 0.5 < scale < 2.0:
                homography = None
                if len(good) >= 8:
                    H, _ = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
                    if H is not None:
                        homography = H.tolist()

                result["inlier_mask"] = [int(v) for v in inl_bool.tolist()]
                result["n_inliers"] = n_inliers
                result["n_distinct_areas"] = evidence
                result["homography"] = homography
                result["score"] = float(np.clip(evidence / evidence_norm, 0.0, 1.0))
                return result

    result["inlier_mask"] = [0] * len(good)
    return result
