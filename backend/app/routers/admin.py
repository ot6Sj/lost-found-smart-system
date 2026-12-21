"""Admin dashboard and maintenance routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Claim, MatchRecord, ObjectItem, User
from app.services.match_service import compute_matches_for_object

router = APIRouter(prefix="/admin", tags=["admin"])


def _require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs.",
        )
    return current_user


@router.get("/stats")
def admin_stats(db: Session = Depends(get_db), _: User = Depends(_require_admin)):
    total_users = db.query(User).count()
    total_objects = db.query(ObjectItem).count()
    lost_open = db.query(ObjectItem).filter(ObjectItem.type == "lost", ObjectItem.status == "open").count()
    found_open = db.query(ObjectItem).filter(ObjectItem.type == "found", ObjectItem.status == "open").count()
    resolved = db.query(ObjectItem).filter(ObjectItem.status == "resolved").count()
    total_matches = db.query(MatchRecord).count()
    strong_matches = db.query(MatchRecord).filter(MatchRecord.label == "strong").count()
    pending_claims = db.query(Claim).filter(Claim.status == "pending").count()

    return {
        "users": total_users,
        "objects_total": total_objects,
        "lost_open": lost_open,
        "found_open": found_open,
        "resolved": resolved,
        "matches_total": total_matches,
        "matches_strong": strong_matches,
        "claims_pending": pending_claims,
    }


@router.post("/recompute-matches")
def recompute_all_matches(db: Session = Depends(get_db), _: User = Depends(_require_admin)):
    lost_items = db.query(ObjectItem).filter(ObjectItem.type == "lost", ObjectItem.status == "open").all()
    total = 0
    for item in lost_items:
        total += len(compute_matches_for_object(db, item))
    return {"recomputed_for": len(lost_items), "matches_updated": total}


@router.get("/objects")
def admin_list_objects(db: Session = Depends(get_db), _: User = Depends(_require_admin)):
    rows = db.query(ObjectItem).order_by(ObjectItem.created_at.desc()).limit(100).all()
    return [
        {
            "id": o.id,
            "type": o.type,
            "status": o.status,
            "title": o.title,
            "category_name": o.category.name if o.category else "",
            "owner_id": o.owner_id,
            "event_date": o.event_date.isoformat(),
        }
        for o in rows
    ]
