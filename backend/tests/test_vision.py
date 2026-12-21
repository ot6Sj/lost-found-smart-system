"""Unit tests for the standalone vision/ package using synthetic images."""

from __future__ import annotations

from datetime import date, timedelta
import numpy as np
import cv2

from vision.features import compute_dhash, extract_color_features, extract_orb, extract_shape_features, hamming_distance_hex
from vision.localization import compute_iou, localize
from vision.matching import (
    classify_score,
    color_similarity,
    combine_scores,
    compute_top1_margin,
    is_valid_candidate,
    match_orb_ransac,
    shape_similarity,
)
from vision.pipeline import analyze_image, compare_with_debug, segment_with_debug
from vision.preprocessing import apply_clahe_gray, gray_world_white_balance, resize_max_side
from vision.quality import assess_quality


def _make_textured_object(bg_color=(235, 235, 235), obj_color=(40, 80, 190), shift=(0, 0)) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    img = np.full((360, 480, 3), bg_color, dtype=np.uint8)
    x1, y1 = 120 + shift[0], 70 + shift[1]
    x2, y2 = 340 + shift[0], 290 + shift[1]
    cv2.rectangle(img, (x1, y1), (x2, y2), obj_color, thickness=cv2.FILLED)
    # Add geometric texture so ORB extracts plenty of keypoints on the object
    rng = np.random.default_rng(42)
    for _ in range(35):
        px = int(rng.integers(x1 + 12, x2 - 12))
        py = int(rng.integers(y1 + 12, y2 - 12))
        rad = int(rng.integers(4, 12))
        col = tuple(int(c) for c in rng.integers(0, 255, size=3))
        cv2.circle(img, (px, py), rad, col, -1)
    cv2.putText(img, "LF2", (x1 + 45, y1 + 120), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (250, 250, 250), 4)
    return img, (x1, y1, x2 - x1, y2 - y1)


def test_quality_flags_dark_and_blurry():
    dark = np.zeros((300, 300, 3), dtype=np.uint8)
    q_dark = assess_quality(dark)
    assert q_dark.is_too_dark
    assert q_dark.is_blurry
    assert not q_dark.is_acceptable

    sharp, _ = _make_textured_object()
    q_sharp = assess_quality(sharp)
    assert q_sharp.width == 480
    assert q_sharp.height == 360
    assert q_sharp.laplacian_variance > 80.0


def test_preprocessing_helpers():
    big = np.full((1200, 1600, 3), 120, dtype=np.uint8)
    resized = resize_max_side(big, 800)
    assert max(resized.shape[:2]) == 800

    wb = gray_world_white_balance(resized)
    assert wb.shape == resized.shape

    clahe = apply_clahe_gray(resized)
    assert clahe.ndim == 2


def test_localization_methods_and_iou():
    img, gt = _make_textured_object()
    for method in ("OTSU", "CANNY", "KMEANS", "GRABCUT", "WATERSHED", "AUTO"):
        res = localize(img, method=method)
        assert res["mask"].shape == img.shape[:2]
        assert res["bbox"] is not None
        iou = compute_iou(res["bbox"], gt)
        assert iou >= 0.4, f"{method} returned low IoU: {iou}"

    manual = localize(img, method="MANUAL", bbox=gt)
    assert compute_iou(manual["bbox"], gt) == 1.0


def test_features_extraction():
    img, gt = _make_textured_object()
    loc = localize(img, method="MANUAL", bbox=gt)

    color = extract_color_features(img, loc["mask"])
    assert len(color["hsv_hist"]) == 39
    assert abs(sum(color["hsv_hist"]) - 1.0) < 1e-3
    assert len(color["lab_moments"]) == 6
    assert len(color["palette"]) == 3

    shape = extract_shape_features(loc["contour"], loc["mask"])
    assert 0.0 < shape["solidity"] <= 1.0
    assert len(shape["hu_moments"]) == 7

    clahe = apply_clahe_gray(img)
    orb = extract_orb(clahe, loc["mask"])
    assert orb["count"] > 20

    h1 = compute_dhash(img)
    h2 = compute_dhash(cv2.flip(img, 1))
    assert hamming_distance_hex(h1, h1) == 0
    assert hamming_distance_hex(h1, h2) > 0


def test_matching_and_ransac_same_object():
    img_a, _ = _make_textured_object(shift=(0, 0))
    img_b, _ = _make_textured_object(shift=(30, -15))

    res_a = analyze_image(img_a, method="AUTO")
    res_b = analyze_image(img_b, method="AUTO")

    s_col = color_similarity(res_a["features"]["color"], res_b["features"]["color"])
    s_shp = shape_similarity(res_a["features"]["shape"], res_b["features"]["shape"])
    orb_m = match_orb_ransac(res_a["features"]["orb"], res_b["features"]["orb"])

    assert s_col > 0.7
    assert s_shp > 0.7
    assert orb_m["n_inliers"] >= 8

    combined = combine_scores(
        score_color=s_col,
        score_shape=s_shp,
        score_orb=orb_m["score"],
        kp_count_a=orb_m["kp_count_a"],
        kp_count_b=orb_m["kp_count_b"],
    )
    assert combined["score_percent"] >= 70.0


def test_dynamic_renormalization_without_orb():
    combined = combine_scores(
        score_color=0.8,
        score_shape=0.8,
        score_orb=0.0,
        kp_count_a=5,
        kp_count_b=10,
        score_location=1.0,
        score_date=1.0,
        margin_pts=12.0,
    )
    assert combined["orb_used"] is True
    assert abs(sum(combined["weights_used"].values()) - 1.0) < 1e-2
    assert combined["label"] == "strong"


def test_candidate_filters():
    today = date.today()
    lost = {"type": "lost", "status": "open", "category_slug": "sac_a_dos", "event_date": today}
    found_ok = {"type": "found", "status": "open", "category_slug": "sac_de_sport", "event_date": today}
    found_old = {"type": "found", "status": "open", "category_slug": "sac_a_dos", "event_date": today - timedelta(days=5)}
    found_wrong_cat = {"type": "found", "status": "open", "category_slug": "cles", "event_date": today}

    assert is_valid_candidate(lost, found_ok) is True
    assert is_valid_candidate(lost, found_old) is False
    assert is_valid_candidate(lost, found_wrong_cat) is False


def test_vision_lab_debug_pipelines():
    img_a, gt = _make_textured_object()
    img_b, _ = _make_textured_object(shift=(20, 10))

    seg = segment_with_debug(img_a, method="OTSU", gt_bbox=gt)
    assert len(seg["steps"]) == 12
    assert seg["iou"] is not None
    assert seg["charts"]["hsv_histogram"].startswith("data:image/png;base64,")

    cmp_res = compare_with_debug(img_a, img_b)
    assert cmp_res["match_image"].startswith("data:image/png;base64,")
    assert "n_inliers" in cmp_res["orb"]


def test_single_candidate_margin_against_hide_floor():
    m_single = compute_top1_margin([48.0])
    assert abs(m_single - 18.0) < 1e-6
    assert classify_score(0.48, margin_pts=m_single)["label"] == "strong"

    m_single_low = compute_top1_margin([42.0])
    assert abs(m_single_low - 12.0) < 1e-6
    assert classify_score(0.42, margin_pts=m_single_low)["label"] == "medium"

    assert abs(compute_top1_margin([55.0, 48.0]) - 7.0) < 1e-6
    assert classify_score(0.55, margin_pts=7.0)["label"] == "medium"
