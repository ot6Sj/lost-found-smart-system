"""High-level orchestration pipeline for Lost & Found Smart System v2."""

from __future__ import annotations

import hashlib
import time
import cv2
import numpy as np

from .debug import (
    apply_mask_cutout,
    draw_contour_and_bbox,
    draw_orb_keypoints,
    encode_png_data_url,
    render_hsv_histogram_chart,
    render_match_visualization,
    render_palette_swatch,
)
from .features import (
    compute_dhash,
    extract_cnn_embedding,
    extract_color_features,
    extract_hsv_histogram,
    extract_orb,
    extract_sift,
    extract_shape_features,
)
from .localization import BBox, compute_iou, localize, localize_otsu, render_candidates_montage
from .matching import color_similarity, combine_scores, match_orb_ransac, shape_similarity
from .preprocessing import preprocess
from .quality import assess_quality

EXTRACTOR_VERSION = "v2.0-classical"
_ANALYSIS_CACHE: dict[tuple, dict] = {}
_CACHE_MAX_SIZE = 12


def _image_digest(img: np.ndarray) -> str:
    return hashlib.sha1(img.tobytes()).hexdigest()


def decode_image_bytes(data: bytes) -> np.ndarray:
    """Decode uploaded raw image bytes into a BGR NumPy array."""
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Impossible de décoder l'image. Format invalide ou fichier corrompu.")
    return img


def _render_teal_mask_overlay(
    img: np.ndarray,
    mask: np.ndarray,
    contour: np.ndarray | None,
) -> np.ndarray:
    """Render translucent teal mask overlay (#0d9488) with contour drawn on top."""
    overlay = img.copy()
    m = mask > 0
    teal_bgr = np.array([136, 148, 13], dtype=np.float32)  # #0d9488 in BGR
    overlay[m] = np.clip(overlay[m].astype(np.float32) * 0.45 + teal_bgr * 0.55, 0, 255).astype(np.uint8)
    if contour is not None and len(contour) >= 3:
        cv2.drawContours(overlay, [contour], -1, (190, 220, 40), 3, cv2.LINE_AA)
    return overlay


def _describe_match_plain_language(s_color: float, s_shape: float, orb_used: bool, n_inliers: int) -> str:
    """Generate a single honest, plain-language summary of what matched."""
    parts = []
    if s_color >= 0.72:
        parts.append("couleurs très proches")
    elif s_color >= 0.50:
        parts.append("couleurs similaires")
    else:
        parts.append("couleurs différentes")

    if s_shape >= 0.72:
        parts.append("forme cohérente")
    elif s_shape >= 0.50:
        parts.append("forme comparable")
    else:
        parts.append("forme différente")

    if orb_used:
        if n_inliers >= 12:
            parts.append(f"{n_inliers} détails ORB alignés")
        elif n_inliers >= 6:
            parts.append(f"{n_inliers} détails ORB partiels")
        else:
            parts.append("peu de détails ORB concordants")
    else:
        parts.append("objet peu texturé (ORB ignoré)")

    text = ", ".join(parts)
    return text[0].upper() + text[1:] + "."


def analyze_image(
    img: np.ndarray,
    method: str = "AUTO",
    bbox: BBox | None = None,
    blur_ksize: int = 5,
    morph_kernel: int = 15,
    otsu_threshold: int | None = None,
    white_balance: bool = True,
    use_grabcut_refinement: bool = False,
    use_cnn: bool = False,
    click: tuple[int, int] | None = None,
) -> dict:
    """Run quality -> preprocessing -> localization -> feature extraction (cached by image hash)."""
    cache_key = (
        _image_digest(img),
        (method or "AUTO").upper(),
        bbox,
        blur_ksize,
        morph_kernel,
        otsu_threshold,
        white_balance,
        use_grabcut_refinement,
        use_cnn,
        click,
    )
    if cache_key in _ANALYSIS_CACHE:
        return _ANALYSIS_CACHE[cache_key]

    t0 = time.perf_counter()
    prep = preprocess(img, max_side=800, white_balance=white_balance, blur_ksize=blur_ksize)
    # Compute Laplacian variance on the 800 px resized image so the blur threshold is consistent
    quality = assess_quality(prep["resized"])
    loc = localize(
        prep["balanced"],
        method=method,
        bbox=bbox,
        blur_ksize=blur_ksize,
        morph_kernel=morph_kernel,
        otsu_threshold=otsu_threshold,
        use_grabcut_refinement=use_grabcut_refinement,
        click=click,
    )

    color_feats = extract_color_features(prep["balanced"], loc["mask"])
    shape_feats = extract_shape_features(loc["contour"], loc["mask"])
    orb_feats = extract_orb(prep["clahe_gray"], loc["mask"], bbox=loc["bbox"], raw_gray=prep["gray"])
    sift_feats = (
        extract_sift(prep["clahe_gray"], loc["mask"], bbox=loc["bbox"], raw_gray=prep["gray"])
        if orb_feats["count"] < 30
        else None
    )
    dhash = compute_dhash(prep["resized"])
    cnn_vec = extract_cnn_embedding(prep["resized"], loc["mask"]) if use_cnn else None
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    result = {
        "extractor_version": EXTRACTOR_VERSION,
        "elapsed_ms": elapsed_ms,
        "quality": quality.to_dict(),
        "preprocessing": prep,
        "localization": loc,
        "features": {
            "color": color_feats,
            "shape": shape_feats,
            "orb": orb_feats,
            "sift": sift_feats,
            "phash": dhash,
            "cnn": cnn_vec,
        },
    }
    if len(_ANALYSIS_CACHE) >= _CACHE_MAX_SIZE:
        _ANALYSIS_CACHE.pop(next(iter(_ANALYSIS_CACHE)))
    _ANALYSIS_CACHE[cache_key] = result
    return result


def segment_with_debug(
    img: np.ndarray,
    method: str = "AUTO",
    bbox: BBox | None = None,
    gt_bbox: BBox | None = None,
    blur_ksize: int = 5,
    morph_kernel: int = 15,
    otsu_threshold: int | None = None,
    white_balance: bool = True,
    click: tuple[int, int] | None = None,
) -> dict:
    """Execute the full Vision Lab pipeline and return base64 PNG images for steps 1-8 and EvidenceViewer layers."""
    res = analyze_image(
        img,
        method=method,
        bbox=bbox,
        blur_ksize=blur_ksize,
        morph_kernel=morph_kernel,
        otsu_threshold=otsu_threshold,
        white_balance=white_balance,
        click=click,
    )
    prep = res["preprocessing"]
    loc = res["localization"]
    feats = res["features"]

    # Always compute Otsu intermediate masks for educational comparison if method != OTSU
    otsu_ref = loc if "mask_gray" in loc else localize_otsu(
        prep["balanced"], blur_ksize=blur_ksize, morph_kernel=morph_kernel, manual_threshold=otsu_threshold
    )

    contour_img = draw_contour_and_bbox(prep["resized"], loc["contour"], loc["bbox"], gt_bbox=gt_bbox)
    mask_overlay_img = _render_teal_mask_overlay(prep["resized"], loc["mask"], loc["contour"])
    cutout_img = apply_mask_cutout(prep["resized"], loc["mask"])
    orb_img = draw_orb_keypoints(cutout_img, feats["orb"]["keypoints"])

    # Compute BOTH masked and unmasked HSV histograms so the Lab toggle shows why masking matters
    hsv_hist_all = [round(float(v), 6) for v in extract_hsv_histogram(prep["balanced"], mask=None)]
    hist_img_mask = render_hsv_histogram_chart(feats["color"]["hsv_hist"])
    hist_img_all = render_hsv_histogram_chart(hsv_hist_all)
    palette_img = render_palette_swatch(feats["color"]["palette"])

    iou = round(compute_iou(loc["bbox"], gt_bbox), 4) if gt_bbox is not None and loc["bbox"] is not None else None

    cand_montage, cand_ranking = None, []
    if loc.get("candidates"):
        cand_montage = render_candidates_montage(loc["candidates"], loc["winner"])
        cand_ranking = [
            {
                "name": c["name"],
                "score": round(c["score"], 3),
                "winner": c["name"] == loc["winner"],
                "from_tap": bool(c.get("from_tap", False)),
            }
            for c in loc["candidates"]
        ]

    steps = [
        {"step": 1, "title": "Origine (800 px)", "image": encode_png_data_url(prep["resized"])},
        {"step": 2, "title": "Niveaux de gris", "image": encode_png_data_url(prep["gray"])},
        {"step": 2, "title": "Canal Saturation", "image": encode_png_data_url(prep["saturation"])},
        {"step": 3, "title": "Flou gaussien", "image": encode_png_data_url(prep["gray_gauss"])},
        {"step": 3, "title": "Flou médian", "image": encode_png_data_url(prep["gray_median"])},
        {"step": 4, "title": "Otsu (gris)", "image": encode_png_data_url(otsu_ref["mask_gray"])},
        {"step": 4, "title": "Otsu (saturation)", "image": encode_png_data_url(otsu_ref["mask_sat"])},
        {"step": 4, "title": "Fusion (OR), ancienne méthode", "image": encode_png_data_url(otsu_ref["mask_fused"])},
        {"step": 5, "title": f"Morphologie ({loc['method']})", "image": encode_png_data_url(loc["mask_morphed"])},
        {"step": 6, "title": "Contour & Boîte", "image": encode_png_data_url(contour_img)},
        {"step": 7, "title": "Objet découpé", "image": encode_png_data_url(cutout_img)},
        {"step": 8, "title": f"Points ORB ({feats['orb']['count']})", "image": encode_png_data_url(orb_img)},
    ]
    if cand_montage is not None:
        steps.insert(
            8,
            {
                "step": 5,
                "title": f"Candidats (gagnant : {loc['winner']})",
                "image": encode_png_data_url(cand_montage),
            },
        )

    return {
        "method": loc["method"],
        "status": loc.get("status", "OK"),
        "elapsed_ms": res["elapsed_ms"],
        "quality": res["quality"],
        "bbox": list(loc["bbox"]) if loc["bbox"] is not None else None,
        "iou": iou,
        "confidence": loc.get("confidence"),
        "candidates": {
            "ranking": cand_ranking,
            "montage": encode_png_data_url(cand_montage) if cand_montage is not None else None,
        },
        "thresholds": otsu_ref.get("thresholds", {}),
        "image_size": {"width": int(prep["resized"].shape[1]), "height": int(prep["resized"].shape[0])},
        "layers": {
            "photo": encode_png_data_url(prep["resized"]),
            "mask": encode_png_data_url(mask_overlay_img),
            "cutout": encode_png_data_url(cutout_img),
            "keypoints": encode_png_data_url(orb_img),
            "bbox": encode_png_data_url(contour_img),
        },
        "features": {
            "palette": feats["color"]["palette"],
            "lab_moments": feats["color"]["lab_moments"],
            "shape": feats["shape"],
            "orb_count": feats["orb"]["count"],
            "phash": feats["phash"],
        },
        "charts": {
            "hsv_histogram": encode_png_data_url(hist_img_mask),
            "hsv_histogram_all": encode_png_data_url(hist_img_all),
            "palette_swatch": encode_png_data_url(palette_img),
        },
        "steps": steps,
    }


def compare_with_debug(
    img_a: np.ndarray,
    img_b: np.ndarray,
    method: str = "AUTO",
    white_balance: bool = True,
) -> dict:
    """Compare two object photos and return full score breakdown, static + interactive RANSAC overlays."""
    res_a = analyze_image(img_a, method=method, white_balance=white_balance)
    res_b = analyze_image(img_b, method=method, white_balance=white_balance)

    s_color = color_similarity(res_a["features"]["color"], res_b["features"]["color"])
    s_shape = shape_similarity(res_a["features"]["shape"], res_b["features"]["shape"])

    orb_a = res_a["features"]["orb"]
    orb_b = res_b["features"]["orb"]
    tex_a = orb_a.get("raw_count", orb_a["count"])
    tex_b = orb_b.get("raw_count", orb_b["count"])
    use_sift = orb_a["count"] < 30 or orb_b["count"] < 30
    if use_sift:
        feats_a = res_a["features"]["sift"] or extract_sift(
            res_a["preprocessing"]["clahe_gray"],
            res_a["localization"]["mask"],
            bbox=res_a["localization"]["bbox"],
        )
        feats_b = res_b["features"]["sift"] or extract_sift(
            res_b["preprocessing"]["clahe_gray"],
            res_b["localization"]["mask"],
            bbox=res_b["localization"]["bbox"],
        )
    else:
        feats_a, feats_b = orb_a, orb_b

    orb_match = match_orb_ransac(feats_a, feats_b)

    combined = combine_scores(
        score_color=s_color,
        score_shape=s_shape,
        score_orb=orb_match["score"],
        kp_count_a=orb_match["kp_count_a"],
        kp_count_b=orb_match["kp_count_b"],
        tex_a=tex_a,
        tex_b=tex_b,
    )
    combined["summary"] = _describe_match_plain_language(
        s_color, s_shape, combined["orb_used"], orb_match["n_inliers"]
    )

    im_a = res_a["preprocessing"]["resized"]
    im_b = res_b["preprocessing"]["resized"]
    kp_a = feats_a["keypoints"]
    kp_b = feats_b["keypoints"]

    match_vis = render_match_visualization(
        im_a,
        kp_a,
        res_a["localization"]["bbox"],
        im_b,
        kp_b,
        orb_match["good_matches"],
        orb_match["inlier_mask"],
        orb_match["homography"],
    )

    # Structured interactive SVG overlay data for MatchLines.jsx
    interactive_lines = []
    for is_inl, m in zip(orb_match["inlier_mask"], orb_match["good_matches"]):
        pa = kp_a[m["queryIdx"]].pt
        pb = kp_b[m["trainIdx"]].pt
        interactive_lines.append(
            {
                "ax": round(float(pa[0]), 1),
                "ay": round(float(pa[1]), 1),
                "bx": round(float(pb[0]), 1),
                "by": round(float(pb[1]), 1),
                "distance": round(float(m["distance"]), 1),
                "inlier": bool(is_inl),
            }
        )

    return {
        "scores": combined,
        "orb": {
            "kp_count_a": orb_match["kp_count_a"],
            "kp_count_b": orb_match["kp_count_b"],
            "n_good": orb_match["n_good"],
            "n_inliers": orb_match["n_inliers"],
            "n_distinct_areas": orb_match["n_distinct_areas"],
            "has_homography": orb_match["homography"] is not None,
        },
        "palette_a": res_a["features"]["color"]["palette"],
        "palette_b": res_b["features"]["color"]["palette"],
        "match_image": encode_png_data_url(match_vis, max_side=1200),
        "match_overlay": {
            "img_a": encode_png_data_url(im_a, max_side=800),
            "img_b": encode_png_data_url(im_b, max_side=800),
            "size_a": {"w": int(im_a.shape[1]), "h": int(im_a.shape[0])},
            "size_b": {"w": int(im_b.shape[1]), "h": int(im_b.shape[0])},
            "n_distinct_areas": orb_match["n_distinct_areas"],
            "lines": interactive_lines,
        },
    }
