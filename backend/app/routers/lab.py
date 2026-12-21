"""Vision Lab routes: step-by-step segmentation and two-photo ORB+RANSAC comparison."""

from __future__ import annotations

import json
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from vision.pipeline import compare_with_debug, decode_image_bytes, segment_with_debug

router = APIRouter(prefix="/lab", tags=["vision-lab"])


def _parse_bbox(raw: str | None) -> tuple[int, int, int, int] | None:
    if not raw or not raw.strip():
        return None
    try:
        vals = json.loads(raw)
        if isinstance(vals, list) and len(vals) == 4:
            return (int(vals[0]), int(vals[1]), int(vals[2]), int(vals[3]))
    except (ValueError, TypeError):
        pass
    raise HTTPException(status_code=400, detail="Format bbox invalide. Attendu: [x, y, w, h].")


@router.post("/segment")
async def lab_segment(
    file: UploadFile = File(...),
    method: str = Form("AUTO"),
    bbox: str | None = Form(None),
    gt_bbox: str | None = Form(None),
    blur_ksize: int = Form(5),
    morph_kernel: int = Form(15),
    otsu_threshold: int | None = Form(None),
    white_balance: bool = Form(True),
    click_x: int | None = Form(None),
    click_y: int | None = Form(None),
):
    """Run full Vision Lab pipeline and return base64 PNG images for steps 1-8."""
    data = await file.read()
    try:
        img = decode_image_bytes(data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed_bbox = _parse_bbox(bbox)
    parsed_gt = _parse_bbox(gt_bbox)
    click = (click_x, click_y) if (click_x is not None and click_y is not None) else None
    result = segment_with_debug(
        img=img,
        method=method,
        bbox=parsed_bbox,
        gt_bbox=parsed_gt,
        blur_ksize=max(3, min(21, blur_ksize)),
        morph_kernel=max(3, min(35, morph_kernel)),
        otsu_threshold=otsu_threshold if (otsu_threshold and 1 <= otsu_threshold <= 254) else None,
        white_balance=white_balance,
        click=click,
    )
    return result


@router.post("/compare")
async def lab_compare(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
    method: str = Form("AUTO"),
    white_balance: bool = Form(True),
):
    """Compare two object photos with ORB + ratio test + RANSAC homography."""
    data_a = await file_a.read()
    data_b = await file_b.read()
    try:
        img_a = decode_image_bytes(data_a)
        img_b = decode_image_bytes(data_b)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return compare_with_debug(img_a, img_b, method=method, white_balance=white_balance)
