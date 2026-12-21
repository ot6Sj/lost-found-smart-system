"""Matches and explainability routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import MatchRecord, ObjectItem
from app.services.match_service import compute_matches_for_object

router = APIRouter(tags=["matches"])


def _serialize_match(m: MatchRecord) -> dict:
    return {
        "id": m.id,
        "lost_object_id": m.lost_object_id,
        "found_object_id": m.found_object_id,
        "score_total": m.score_total,
        "score_percent": round(m.score_total * 100.0, 1),
        "score_color": m.score_color,
        "score_shape": m.score_shape,
        "score_orb": m.score_orb,
        "score_location": m.score_location,
        "score_date": m.score_date,
        "score_inliers": m.score_inliers,
        "label": m.label,
        "debug_image_url": f"/storage/debug/{m.debug_image_path}" if m.debug_image_path else None,
        "disclaimer": "Ressemblance visuelle, pas une certitude.",
    }


@router.get("/objects/{object_id}/matches")
def get_object_matches(object_id: int, recompute: bool = False, db: Session = Depends(get_db)):
    obj = db.get(ObjectItem, object_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Objet introuvable.")

    if recompute:
        compute_matches_for_object(db, obj)

    if obj.type == "lost":
        rows = db.query(MatchRecord).filter(MatchRecord.lost_object_id == obj.id).order_by(MatchRecord.score_total.desc()).all()
    else:
        rows = db.query(MatchRecord).filter(MatchRecord.found_object_id == obj.id).order_by(MatchRecord.score_total.desc()).all()

    return [_serialize_match(r) for r in rows]


@router.get("/matches/{match_id}/explain")
def explain_match(match_id: int, db: Session = Depends(get_db)):
    match = db.get(MatchRecord, match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Correspondance introuvable.")
    return _serialize_match(match)
