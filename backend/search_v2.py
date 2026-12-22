"""Run with uvicorn search_v2:app. The original v1 search and evaluation stay unchanged."""

import logging
from pathlib import Path

from fastapi import Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import UPLOADS_DIR
from app.core.database import get_db
from app.main import app
from app.models.entities import Category, ImageItem, ObjectItem
from app.routers.search import search_by_photo
from clip_category import detect_category
from vision.pipeline import decode_image_bytes


@app.post("/search/auto", tags=["search"])
async def automatic_search(
    file: UploadFile = File(...),
    type: str | None = Form(None),
    method: str = Form("AUTO"),
    db: Session = Depends(get_db),
):
    try:
        img = decode_image_bytes(await file.read())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    query = (select(Category.slug, ImageItem.file_path)
             .select_from(ObjectItem)
             .join(Category, Category.id == ObjectItem.category_id)
             .join(ImageItem, ImageItem.object_id == ObjectItem.id)
             .where(ObjectItem.status == "open"))
    if type in ("lost", "found"):
        query = query.where(ObjectItem.type == type)
    gallery = [(slug, path) for slug, path in db.execute(query)
               if Path(path).resolve().is_relative_to(UPLOADS_DIR.resolve())]
    if not gallery:
        return {"results": [], "reason": "empty"}
    try:
        slug = await run_in_threadpool(detect_category, img, gallery)
    except Exception:
        logging.exception("CLIP classification unavailable. Check install_clip.py.")
        return {"results": [], "reason": "unavailable"}
    if not slug:
        return {"results": [], "reason": "uncertain"}

    # An absent category must never fall back to searching every object.
    category = db.scalar(select(Category).where(Category.slug == slug))
    if category is None:
        return {"results": [], "reason": "absent"}
    await file.seek(0)
    response = await search_by_photo(file=file, type=type, category_slug=slug, method=method, db=db)
    response["detected_category"] = {"slug": slug, "name": category.name}
    response["results"] = [r for r in response["results"] if r["object"]["category_slug"] == slug]
    return response
