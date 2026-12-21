"""Claims and notifications routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Claim, MatchRecord, Notification, ObjectItem, User
from app.schemas.api import ClaimCreate, ClaimDecision

router = APIRouter(tags=["claims"])


@router.post("/matches/{match_id}/claim")
def create_claim(
    match_id: int,
    payload: ClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    match = db.get(MatchRecord, match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Correspondance introuvable.")

    claim = Claim(
        match_id=match.id,
        claimant_id=current_user.id,
        answer_text=payload.answer_text.strip(),
        status="pending",
    )
    db.add(claim)

    found_obj = db.get(ObjectItem, match.found_object_id)
    if found_obj:
        db.add(
            Notification(
                user_id=found_obj.owner_id,
                title="Nouvelle réclamation",
                body=f"Un utilisateur réclame l'objet trouvé #{found_obj.id}.",
            )
        )
    db.commit()
    db.refresh(claim)
    return {"id": claim.id, "status": claim.status, "match_id": claim.match_id}


@router.post("/claims/{claim_id}/decision")
def decide_claim(
    claim_id: int,
    payload: ClaimDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    claim = db.get(Claim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Réclamation introuvable.")
    match = db.get(MatchRecord, claim.match_id)
    found_obj = db.get(ObjectItem, match.found_object_id) if match else None
    if not found_obj or found_obj.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Seul le trouveur peut décider.")

    claim.status = payload.decision
    if payload.decision == "accepted":
        found_obj.status = "resolved"
        lost_obj = db.get(ObjectItem, match.lost_object_id)
        if lost_obj:
            lost_obj.status = "resolved"
    db.commit()
    return {"id": claim.id, "status": claim.status}


@router.get("/claims/incoming")
def list_incoming_claims(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return claims targeting objects found by the current user."""
    my_found_ids = [
        o.id for o in db.query(ObjectItem).filter(ObjectItem.owner_id == current_user.id, ObjectItem.type == "found").all()
    ]
    if not my_found_ids:
        return []
    matches = db.query(MatchRecord).filter(MatchRecord.found_object_id.in_(my_found_ids)).all()
    match_ids = [m.id for m in matches]
    if not match_ids:
        return []
    claims = db.query(Claim).filter(Claim.match_id.in_(match_ids)).order_by(Claim.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "match_id": c.match_id,
            "claimant_id": c.claimant_id,
            "answer_text": c.answer_text,
            "status": c.status,
            "created_at": c.created_at.isoformat(),
        }
        for c in claims
    ]


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return [
        {"id": n.id, "title": n.title, "body": n.body, "is_read": n.is_read, "created_at": n.created_at.isoformat()}
        for n in rows
    ]


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    n = db.get(Notification, notification_id)
    if not n or n.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification introuvable.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}
