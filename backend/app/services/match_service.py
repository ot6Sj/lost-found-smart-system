"""Feature persistence and matching service connecting ORM models to vision/."""

from __future__ import annotations

import json
from pathlib import Path
import uuid
import cv2
from sqlalchemy.orm import Session

from app.core.config import DEBUG_DIR, MASKS_DIR
from app.models.entities import (
    DetectedObject,
    ImageItem,
    MatchRecord,
    Notification,
    ObjectFeature,
    ObjectItem,
)
from vision.debug import render_match_visualization
from vision.features import extract_sift
from vision.preprocessing import apply_clahe_gray, resize_max_side
from vision.matching import (
    color_similarity,
    combine_scores,
    compute_date_score,
    compute_location_score,
    is_valid_candidate,
    match_orb_ransac,
    shape_similarity,
)
from vision.pipeline import EXTRACTOR_VERSION, analyze_image


def persist_image_analysis(
    db: Session,
    image_row: ImageItem,
    img_bgr,
    analysis: dict,
) -> DetectedObject:
    """Save mask image, bounding box metadata, and all extracted feature rows."""
    loc = analysis["localization"]
    feats = analysis["features"]
    q = analysis["quality"]

    image_row.width = q["width"]
    image_row.height = q["height"]
    image_row.laplacian_variance = q["laplacian_variance"]
    image_row.mean_brightness = q["mean_brightness"]
    image_row.is_acceptable = q["is_acceptable"]

    mask_filename = f"mask_{image_row.id}_{uuid.uuid4().hex[:8]}.png"
    mask_path = MASKS_DIR / mask_filename
    cv2.imwrite(str(mask_path), loc["mask"])

    x, y, bw, bh = loc["bbox"]
    detected = DetectedObject(
        image_id=image_row.id,
        method=loc["method"],
        bbox_x=int(x),
        bbox_y=int(y),
        bbox_w=int(bw),
        bbox_h=int(bh),
        mask_path=mask_filename,
    )
    db.add(detected)

    # Remove old features if re-analyzing
    db.query(ObjectFeature).filter(ObjectFeature.image_id == image_row.id).delete()

    feature_rows = [
        ("HSV_HIST", feats["color"]["hsv_hist"]),
        ("LAB_MOMENTS", feats["color"]["lab_moments"]),
        ("PALETTE", feats["color"]["palette"]),
        ("HU", feats["shape"]["hu_moments"]),
        ("SHAPE_STATS", feats["shape"]),
        (
            "ORB",
            {
                "descriptor_type": feats["orb"].get("descriptor_type", "ORB"),
                "keypoints_json": feats["orb"]["keypoints_json"],
                "descriptors_json": feats["orb"]["descriptors_json"],
                "count": feats["orb"]["count"],
                "raw_count": feats["orb"].get("raw_count", feats["orb"]["count"]),
            },
        ),
        ("PHASH", feats["phash"]),
    ]
    if feats.get("sift") is not None:
        feature_rows.append(
            (
                "SIFT",
                {
                    "descriptor_type": "SIFT",
                    "keypoints_json": feats["sift"]["keypoints_json"],
                    "descriptors_json": feats["sift"]["descriptors_json"],
                    "count": feats["sift"]["count"],
                },
            )
        )
    for ftype, payload in feature_rows:
        db.add(
            ObjectFeature(
                image_id=image_row.id,
                feature_type=ftype,
                extractor_version=EXTRACTOR_VERSION,
                payload_json=json.dumps(payload),
            )
        )

    db.commit()
    db.refresh(detected)
    return detected


def _load_image_features(image_row: ImageItem) -> dict:
    by_type = {f.feature_type: json.loads(f.payload_json) for f in image_row.features}
    return {
        "color": {
            "hsv_hist": by_type.get("HSV_HIST", []),
            "lab_moments": by_type.get("LAB_MOMENTS", []),
            "palette": by_type.get("PALETTE", []),
        },
        "shape": by_type.get("SHAPE_STATS", {}),
        "orb": by_type.get("ORB", {"descriptor_type": "ORB", "keypoints_json": [], "descriptors_json": [], "count": 0}),
        "sift": by_type.get("SIFT"),
        "phash": by_type.get("PHASH", ""),
    }


def _reconstruct_kp(orb_dict: dict) -> list[cv2.KeyPoint]:
    return [
        cv2.KeyPoint(x=kp["pt"][0], y=kp["pt"][1], size=kp.get("size", 1.0), angle=kp.get("angle", -1.0))
        for kp in orb_dict.get("keypoints_json", [])
    ]


def _ensure_sift(img_row: ImageItem, feats: dict) -> dict:
    if feats.get("sift"):
        return feats["sift"]
    img_bgr = cv2.imread(img_row.file_path)
    if img_bgr is None:
        return {"descriptor_type": "SIFT", "keypoints_json": [], "descriptors_json": [], "count": 0}
    resized = resize_max_side(img_bgr, 800)
    clahe_gray = apply_clahe_gray(resized)
    mask = None
    bbox = None
    if img_row.detected:
        d = img_row.detected
        bbox = (d.bbox_x, d.bbox_y, d.bbox_w, d.bbox_h)
        if d.mask_path:
            mask = cv2.imread(str(MASKS_DIR / d.mask_path), cv2.IMREAD_GRAYSCALE)
    sift = extract_sift(clahe_gray, mask, bbox=bbox)
    return {
        "descriptor_type": "SIFT",
        "keypoints_json": sift["keypoints_json"],
        "descriptors_json": sift["descriptors_json"],
        "count": sift["count"],
    }


def compute_matches_for_object(db: Session, obj: ObjectItem, min_visible_score: float = 0.30) -> list[MatchRecord]:
    """Compare an object against valid opposite-type open candidates and persist match records."""
    if not obj.images:
        return []

    source_meta = {
        "type": obj.type,
        "status": obj.status,
        "category_slug": obj.category.slug if obj.category else "",
        "event_date": obj.event_date,
    }
    opposite_type = "found" if obj.type == "lost" else "lost"
    candidates = (
        db.query(ObjectItem)
        .filter(ObjectItem.type == opposite_type, ObjectItem.status == "open")
        .all()
    )

    src_img_row = obj.images[0]
    src_feats = _load_image_features(src_img_row)
    src_zone = obj.zone.slug if obj.zone else None

    saved_matches: list[MatchRecord] = []

    for cand in candidates:
        if not cand.images:
            continue
        cand_meta = {
            "type": cand.type,
            "status": cand.status,
            "category_slug": cand.category.slug if cand.category else "",
            "event_date": cand.event_date,
        }
        if not is_valid_candidate(source_meta, cand_meta):
            continue

        cand_img_row = cand.images[0]
        cand_feats = _load_image_features(cand_img_row)

        s_color = color_similarity(src_feats["color"], cand_feats["color"])
        s_shape = shape_similarity(src_feats["shape"], cand_feats["shape"])

        use_sift = src_feats["orb"].get("count", 0) < 30 or cand_feats["orb"].get("count", 0) < 30
        if use_sift:
            det_a = _ensure_sift(src_img_row, src_feats)
            det_b = _ensure_sift(cand_img_row, cand_feats)
        else:
            det_a, det_b = src_feats["orb"], cand_feats["orb"]
        orb_res = match_orb_ransac(det_a, det_b)
        s_loc = compute_location_score(src_zone, cand.zone.slug if cand.zone else None)
        s_date = compute_date_score(obj.event_date, cand.event_date)

        combined = combine_scores(
            score_color=s_color,
            score_shape=s_shape,
            score_orb=orb_res["score"],
            kp_count_a=orb_res["kp_count_a"],
            kp_count_b=orb_res["kp_count_b"],
            tex_a=src_feats["orb"].get("raw_count", src_feats["orb"].get("count", 0)),
            tex_b=cand_feats["orb"].get("raw_count", cand_feats["orb"].get("count", 0)),
            score_location=s_loc,
            score_date=s_date,
        )

        if combined["score_total"] < min_visible_score:
            continue

        lost_id = obj.id if obj.type == "lost" else cand.id
        found_id = cand.id if obj.type == "lost" else obj.id

        # Render debug match visualization image
        debug_filename = ""
        src_path = Path(src_img_row.file_path)
        cand_path = Path(cand_img_row.file_path)
        if src_path.exists() and cand_path.exists():
            im_a = cv2.imread(str(src_path))
            im_b = cv2.imread(str(cand_path))
            if im_a is not None and im_b is not None:
                from vision.preprocessing import resize_max_side

                im_a = resize_max_side(im_a, 800)
                im_b = resize_max_side(im_b, 800)
                bbox_a = None
                if src_img_row.detected:
                    d = src_img_row.detected
                    bbox_a = (d.bbox_x, d.bbox_y, d.bbox_w, d.bbox_h)
                vis = render_match_visualization(
                    im_a,
                    _reconstruct_kp(src_feats["orb"]),
                    bbox_a,
                    im_b,
                    _reconstruct_kp(cand_feats["orb"]),
                    orb_res["good_matches"],
                    orb_res["inlier_mask"],
                    orb_res["homography"],
                )
                debug_filename = f"match_{lost_id}_{found_id}.png"
                cv2.imwrite(str(DEBUG_DIR / debug_filename), vis)

        existing = (
            db.query(MatchRecord)
            .filter(MatchRecord.lost_object_id == lost_id, MatchRecord.found_object_id == found_id)
            .first()
        )
        if existing:
            match_row = existing
        else:
            match_row = MatchRecord(lost_object_id=lost_id, found_object_id=found_id)
            db.add(match_row)

        match_row.score_total = combined["score_total"]
        match_row.score_color = combined["score_color"]
        match_row.score_shape = combined["score_shape"]
        match_row.score_orb = combined["score_orb"]
        match_row.score_location = combined["score_location"]
        match_row.score_date = combined["score_date"]
        match_row.score_inliers = orb_res["n_inliers"]
        match_row.label = combined["label"]
        match_row.debug_image_path = debug_filename

        if combined["notify"]:
            target_owner = obj.owner_id if obj.type == "lost" else cand.owner_id
            db.add(
                Notification(
                    user_id=target_owner,
                    title="Correspondance forte détectée",
                    body=f"Ressemblance visuelle de {combined['score_percent']}% pour l'objet #{lost_id}.",
                )
            )

        saved_matches.append(match_row)

    db.commit()
    return sorted(saved_matches, key=lambda m: m.score_total, reverse=True)
