"""Smart search by photo and metadata filters."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import ObjectItem
from app.routers.objects import serialize_object
from vision.matching import color_similarity, combine_scores, match_orb_ransac, shape_similarity
from vision.pipeline import analyze_image, decode_image_bytes

router = APIRouter(prefix="/search", tags=["search"])


@router.post("")
async def search_by_photo(
    file: UploadFile = File(...),
    type: str | None = Form(None),
    category_slug: str | None = Form(None),
    method: str = Form("AUTO"),
    db: Session = Depends(get_db),
):
    """Compare an uploaded query photo against all open items and return ranked matches."""
    raw = await file.read()
    try:
        img = decode_image_bytes(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    query_analysis = analyze_image(img, method=method)
    q_color = query_analysis["features"]["color"]
    q_shape = query_analysis["features"]["shape"]
    q_orb = query_analysis["features"]["orb"]

    q = db.query(ObjectItem).filter(ObjectItem.status == "open")
    if type in ("lost", "found"):
        q = q.filter(ObjectItem.type == type)
    items = q.all()

    results = []
    for item in items:
        if category_slug and item.category and item.category.slug != category_slug:
            continue
        if not item.images:
            continue
        by_type = {f.feature_type: json.loads(f.payload_json) for f in item.images[0].features}
        cand_color = {
            "hsv_hist": by_type.get("HSV_HIST", []),
            "lab_moments": by_type.get("LAB_MOMENTS", []),
        }
        cand_shape = by_type.get("SHAPE_STATS", {})
        cand_orb = by_type.get("ORB", {"keypoints_json": [], "descriptors_json": [], "count": 0})

        s_col = color_similarity(q_color, cand_color)
        s_shp = shape_similarity(q_shape, cand_shape)
        orb_res = match_orb_ransac(q_orb, cand_orb)

        combined = combine_scores(
            score_color=s_col,
            score_shape=s_shp,
            score_orb=orb_res["score"],
            kp_count_a=orb_res["kp_count_a"],
            kp_count_b=orb_res["kp_count_b"],
        )
        results.append(
            {
                "object": serialize_object(item),
                "scores": combined,
                "n_inliers": orb_res["n_inliers"],
            }
        )

    results.sort(key=lambda r: r["scores"]["score_total"], reverse=True)
    return {
        "query_quality": query_analysis["quality"],
        "query_palette": q_color["palette"],
        "results": results[:20],
    }
