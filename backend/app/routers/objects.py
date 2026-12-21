"""Object declaration and listing routes."""

from __future__ import annotations

from datetime import date
import json
import uuid
import cv2
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import UPLOADS_DIR
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Category, ImageItem, ObjectItem, User, Zone
from app.services.match_service import compute_matches_for_object, persist_image_analysis
from vision.pipeline import analyze_image, decode_image_bytes

router = APIRouter(prefix="/objects", tags=["objects"])


def serialize_object(obj: ObjectItem) -> dict:
    img_url = None
    mask_url = None
    bbox = None
    method = None
    palette = []

    if obj.images:
        img = obj.images[0]
        img_url = f"/storage/uploads/{img.file_path.split('/')[-1].split(chr(92))[-1]}"
        if img.detected:
            d = img.detected
            bbox = [d.bbox_x, d.bbox_y, d.bbox_w, d.bbox_h]
            method = d.method
            if d.mask_path:
                mask_url = f"/storage/masks/{d.mask_path}"
        for f in img.features:
            if f.feature_type == "PALETTE":
                palette = json.loads(f.payload_json)
                break

    return {
        "id": obj.id,
        "owner_id": obj.owner_id,
        "type": obj.type,
        "status": obj.status,
        "title": obj.title,
        "description": obj.description,
        "category_slug": obj.category.slug if obj.category else "",
        "category_name": obj.category.name if obj.category else "",
        "zone_slug": obj.zone.slug if obj.zone else None,
        "zone_name": obj.zone.name if obj.zone else None,
        "event_date": obj.event_date.isoformat(),
        "verification_question": obj.verification_question,
        "image_url": img_url,
        "mask_url": mask_url,
        "bbox": bbox,
        "method": method,
        "palette": palette,
    }


@router.get("/meta")
def get_metadata(db: Session = Depends(get_db)):
    return {
        "categories": [{"slug": c.slug, "name": c.name, "family": c.family} for c in db.query(Category).all()],
        "zones": [{"slug": z.slug, "name": z.name} for z in db.query(Zone).all()],
    }


@router.get("")
def list_objects(type: str | None = None, db: Session = Depends(get_db)):
    q = db.query(ObjectItem)
    if type in ("lost", "found"):
        q = q.filter(ObjectItem.type == type)
    items = q.order_by(ObjectItem.created_at.desc()).all()
    return [serialize_object(i) for i in items]


@router.get("/mine")
def list_my_objects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    items = (
        db.query(ObjectItem)
        .filter(ObjectItem.owner_id == current_user.id)
        .order_by(ObjectItem.created_at.desc())
        .all()
    )
    return [serialize_object(i) for i in items]


@router.get("/history")
def list_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    items = (
        db.query(ObjectItem)
        .filter(ObjectItem.owner_id == current_user.id, ObjectItem.status == "resolved")
        .order_by(ObjectItem.created_at.desc())
        .all()
    )
    return [serialize_object(i) for i in items]


@router.get("/{object_id}")
def get_object(object_id: int, db: Session = Depends(get_db)):
    obj = db.get(ObjectItem, object_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Objet introuvable.")
    return serialize_object(obj)


@router.put("/{object_id}/bbox")
def update_object_bbox(
    object_id: int,
    bbox: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow owner to manually refine the object bounding box and recompute features/matches."""
    obj = db.get(ObjectItem, object_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Objet introuvable.")
    if obj.owner_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Action non autorisée.")
    if not obj.images:
        raise HTTPException(status_code=400, detail="Aucune image associée.")

    try:
        vals = json.loads(bbox)
        parsed_bbox = (int(vals[0]), int(vals[1]), int(vals[2]), int(vals[3]))
    except (ValueError, TypeError, IndexError) as exc:
        raise HTTPException(status_code=400, detail="Format bbox invalide. Attendu: [x, y, w, h].") from exc

    img_row = obj.images[0]
    img_bgr = cv2.imread(img_row.file_path)
    if img_bgr is None:
        raise HTTPException(status_code=404, detail="Fichier image introuvable.")

    analysis = analyze_image(img_bgr, method="MANUAL", bbox=parsed_bbox)
    persist_image_analysis(db, img_row, img_bgr, analysis)
    db.refresh(obj)
    matches = compute_matches_for_object(db, obj)
    return {"object": serialize_object(obj), "matches_found": len(matches)}


@router.post("")
async def create_object(
    type: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    category_slug: str = Form(...),
    zone_slug: str | None = Form(None),
    event_date: str | None = Form(None),
    verification_question: str | None = Form(None),
    method: str = Form("AUTO"),
    bbox: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if type not in ("lost", "found"):
        raise HTTPException(status_code=400, detail="Le type doit être 'lost' ou 'found'.")

    cat = db.query(Category).filter(Category.slug == category_slug).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Catégorie invalide.")

    zone = db.query(Zone).filter(Zone.slug == zone_slug).first() if zone_slug else None
    parsed_date = date.fromisoformat(event_date) if event_date else date.today()

    raw = await file.read()
    try:
        img_bgr = decode_image_bytes(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed_bbox = None
    if bbox and bbox.strip():
        vals = json.loads(bbox)
        parsed_bbox = (int(vals[0]), int(vals[1]), int(vals[2]), int(vals[3]))

    obj = ObjectItem(
        owner_id=current_user.id,
        type=type,
        status="open",
        title=title.strip(),
        description=description.strip(),
        category_id=cat.id,
        zone_id=zone.id if zone else None,
        event_date=parsed_date,
        verification_question=verification_question.strip() if verification_question else None,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)

    filename = f"obj_{obj.id}_{uuid.uuid4().hex[:8]}.jpg"
    dest = UPLOADS_DIR / filename
    cv2.imwrite(str(dest), img_bgr)

    img_row = ImageItem(object_id=obj.id, file_path=str(dest))
    db.add(img_row)
    db.commit()
    db.refresh(img_row)

    analysis = analyze_image(img_bgr, method=method, bbox=parsed_bbox)
    persist_image_analysis(db, img_row, img_bgr, analysis)
    db.refresh(obj)

    matches = compute_matches_for_object(db, obj)
    return {
        "object": serialize_object(obj),
        "quality": analysis["quality"],
        "matches_found": len(matches),
    }
