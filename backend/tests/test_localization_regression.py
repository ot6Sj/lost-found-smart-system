"""Regression tests for candidate-based localization and tap-seeded GrabCut."""

from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from vision.features import extract_orb, extract_sift
from vision.localization import localize
from vision.localization.utils import compute_iou
from vision.matching import match_orb_ransac
from vision.pipeline import segment_with_debug


def _make_sample_scene() -> tuple[np.ndarray, tuple[int, int, int, int]]:
    img = np.full((360, 480, 3), (225, 225, 225), dtype=np.uint8)
    gt = (130, 80, 220, 200)
    x, y, w, h = gt
    cv2.rectangle(img, (x, y), (x + w, y + h), (180, 90, 40), -1)
    cv2.putText(img, "BAG", (x + 45, y + 115), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (250, 250, 250), 4)
    return img, gt


def test_auto_candidates_locks_on_synthetic_and_dataset():
    img, gt = _make_sample_scene()
    res = localize(img, method="AUTO")
    assert res["contour"] is not None
    assert compute_iou(res["bbox"], gt) > 0.7
    assert "candidates" in res and len(res["candidates"]) > 0

    # Also verify on sample dataset images if present
    dataset_dir = Path(__file__).resolve().parent.parent.parent / "evaluation" / "dataset"
    for name in ("sac_01_ref1.jpg", "bouteille_01_ref1.jpg"):
        p = dataset_dir / name
        if p.exists():
            sample = cv2.imread(str(p))
            out = localize(sample, method="AUTO")
            assert out["contour"] is not None
            assert out["bbox"] is not None


def test_tap_seeded_grabcut_and_lab_endpoint():
    img, gt = _make_sample_scene()
    cx, cy = gt[0] + gt[2] // 2, gt[1] + gt[3] // 2

    dbg = segment_with_debug(img, method="AUTO", gt_bbox=gt, click=(cx, cy))
    assert dbg["method"] == "GRABCUT_SEEDED"
    assert dbg["candidates"]["montage"].startswith("data:image/png;base64,")
    assert len(dbg["candidates"]["ranking"]) > 0
    assert any(s["title"].startswith("Candidats (gagnant :") for s in dbg["steps"])
    assert any(s["title"] == "Fusion (OR), ancienne méthode" for s in dbg["steps"])

    ok, buf = cv2.imencode(".png", img)
    assert ok
    with TestClient(app) as client:
        r = client.post(
            "/lab/segment",
            files={"file": ("scene.png", buf.tobytes(), "image/png")},
            data={"method": "AUTO", "click_x": str(cx), "click_y": str(cy)},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["method"] == "GRABCUT_SEEDED"
        assert body["confidence"] is not None


def test_orb_crop_upscale_and_sift_fallback():
    # Low-texture matte object with subtle logo: test ORB + separate SIFT extractor
    gray = np.full((360, 480), 210, dtype=np.uint8)
    mask = np.zeros((360, 480), dtype=np.uint8)
    bbox = (180, 120, 120, 90)
    x, y, w, h = bbox
    gray[y : y + h, x : x + w] = 90
    mask[y : y + h, x : x + w] = 255
    cv2.circle(gray, (x + 60, y + 45), 14, 130, 2)

    orb_feats = extract_orb(gray, mask, bbox=bbox, target_size=400)
    assert orb_feats["descriptor_type"] == "ORB"
    for kp in orb_feats["keypoints"]:
        assert x - 2 <= kp.pt[0] <= x + w + 2
        assert y - 2 <= kp.pt[1] <= y + h + 2

    sift_feats = extract_sift(gray, mask, bbox=bbox, target_size=400)
    assert sift_feats["descriptor_type"] == "SIFT"

    # Never mix ORB and SIFT in one comparison
    mixed = match_orb_ransac(orb_feats, sift_feats)
    assert mixed["n_good"] == 0
    assert mixed["score"] == 0.0
