"""Image pre-analysis route used during declaration forms."""

from __future__ import annotations

import json
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from vision.debug import apply_mask_cutout, draw_contour_and_bbox, encode_png_data_url
from vision.pipeline import analyze_image, decode_image_bytes

router = APIRouter(prefix="/images", tags=["images"])


@router.post("/analyze")
async def analyze_uploaded_image(
    file: UploadFile = File(...),
    method: str = Form("AUTO"),
    bbox: str | None = Form(None),
    white_balance: bool = Form(True),
):
    """Return image quality report, proposed bbox/mask preview, and dominant color palette."""
    data = await file.read()
    try:
        img = decode_image_bytes(data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed_bbox = None
    if bbox and bbox.strip():
        vals = json.loads(bbox)
        parsed_bbox = (int(vals[0]), int(vals[1]), int(vals[2]), int(vals[3]))

    analysis = analyze_image(img, method=method, bbox=parsed_bbox, white_balance=white_balance)
    loc = analysis["localization"]
    prep = analysis["preprocessing"]
    preview_box = draw_contour_and_bbox(prep["resized"], loc["contour"], loc["bbox"])
    cutout = apply_mask_cutout(prep["resized"], loc["mask"])

    return {
        "method": loc["method"],
        "elapsed_ms": analysis["elapsed_ms"],
        "quality": analysis["quality"],
        "bbox": list(loc["bbox"]),
        "palette": analysis["features"]["color"]["palette"],
        "shape": analysis["features"]["shape"],
        "orb_count": analysis["features"]["orb"]["count"],
        "preview_bbox": encode_png_data_url(preview_box),
        "preview_cutout": encode_png_data_url(cutout),
        "preview_mask": encode_png_data_url(loc["mask"]),
    }
