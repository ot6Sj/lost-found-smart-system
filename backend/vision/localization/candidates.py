"""Candidate-based localization: build several masks, score each for 'object-likeness',
keep the best, and fall back to seeded GrabCut."""

from __future__ import annotations

import cv2
import numpy as np

from .canny import localize_canny
from .utils import morph_cleanup

TEAL_BGR = (136, 148, 13)  # #0D9488


# ---------- helpers ----------
def _otsu(channel: np.ndarray) -> np.ndarray:
    return cv2.threshold(channel, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(mask)
    cv2.drawContours(out, cnts, -1, 255, cv2.FILLED)
    return out


def _strip(h: int, w: int) -> int:
    return max(8, min(h, w) // 12)


def _normalize_u8(d: np.ndarray) -> np.ndarray:
    return cv2.normalize(d, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)


def _background_distance(lab: np.ndarray) -> np.ndarray:
    """Distance of every pixel to the background colors learned (K-means) on a border strip."""
    h, w = lab.shape[:2]
    m = _strip(h, w)
    parts = [lab[:m], lab[-m:], lab[m:-m, :m], lab[m:-m, -m:]]
    strip = np.concatenate([p.reshape(-1, 3) for p in parts]).astype(np.float32)
    sample = np.ascontiguousarray(strip[::6])
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, _, centers = cv2.kmeans(sample, 4, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    px = lab.reshape(-1, 1, 3).astype(np.float32)
    d = np.linalg.norm(px - centers[None], axis=2).min(axis=1).reshape(h, w)
    return _normalize_u8(d)


def _center_color_distance(lab: np.ndarray) -> np.ndarray:
    """Distance to the median color of a small central patch (seed-based, like region growing)."""
    h, w = lab.shape[:2]
    ph, pw = max(4, h // 10), max(4, w // 10)
    y0, x0 = h // 2 - ph // 2, w // 2 - pw // 2
    ref = np.median(lab[y0 : y0 + ph, x0 : x0 + pw].reshape(-1, 3), axis=0).astype(np.float32)
    return _normalize_u8(np.linalg.norm(lab.astype(np.float32) - ref, axis=2))


def _border_edge_density(gray: np.ndarray) -> float:
    e = cv2.Canny(gray, 50, 150)
    h, w = e.shape
    m = _strip(h, w)
    parts = [e[:m].ravel(), e[-m:].ravel(), e[:, :m].ravel(), e[:, -m:].ravel()]
    return float(np.concatenate(parts).mean() / 255.0)


# ---------- scoring ----------
def object_score(c: np.ndarray, h: int, w: int) -> float:
    """High = compact, centered, solid, reasonable size, not glued to the image border."""
    area = cv2.contourArea(c)
    frac = area / (h * w)
    if not 0.03 < frac < 0.70:
        return -1.0
    x, y, bw, bh = cv2.boundingRect(c)
    touches = x <= 2 or y <= 2 or x + bw >= w - 2 or y + bh >= h - 2
    center = 1 - 2 * np.hypot((x + bw / 2 - w / 2) / w, (y + bh / 2 - h / 2) / h)
    solidity = area / max(cv2.contourArea(cv2.convexHull(c)), 1.0)
    return float(0.4 * center + 0.4 * solidity + 0.2 * min(frac / 0.15, 1.0) - (0.5 if touches else 0.0))


# ---------- candidates ----------
def build_candidates(img: np.ndarray, blur_ksize: int = 5, morph_kernel: int = 15) -> dict[str, np.ndarray]:
    k = max(3, int(blur_ksize) | 1)
    blur = cv2.GaussianBlur(img, (k, k), 0)
    gray = cv2.cvtColor(blur, cv2.COLOR_BGR2GRAY)
    sat = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV)[..., 1]
    lab = cv2.cvtColor(blur, cv2.COLOR_BGR2LAB)

    raw = {
        "otsu_gray": _otsu(gray),
        "otsu_sat": _otsu(sat),
        "bg_distance": _otsu(_background_distance(lab)),
        "center_seed": _otsu(_center_color_distance(lab)),
    }
    cands: dict[str, np.ndarray] = {}
    for name, m in raw.items():
        # polarity is decided by the score, never by a "white border" rule
        for suffix, mm in (("", m), ("_inv", cv2.bitwise_not(m))):
            cands[name + suffix] = _fill_holes(morph_cleanup(mm, kernel_size=morph_kernel))

    if _border_edge_density(gray) < 0.08:  # a fibrous pad disables Canny
        c = localize_canny(img, blur_ksize=blur_ksize, morph_kernel=morph_kernel)
        if c.get("contour") is not None:
            cands["canny"] = c["mask"]
    return cands


def rank_candidates(cands: dict[str, np.ndarray], shape: tuple[int, int]) -> list[dict]:
    h, w = shape
    ranked = []
    for name, mask in cands.items():
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best, best_s = None, -1.0
        for c in cnts:
            s = object_score(c, h, w)
            if s > best_s:
                best, best_s = c, s
        blob = np.zeros_like(mask)
        if best is not None:
            cv2.drawContours(blob, [best], -1, 255, cv2.FILLED)
        ranked.append({"name": name, "score": best_s, "contour": best, "mask": mask, "blob": blob})
    return sorted(ranked, key=lambda r: r["score"], reverse=True)


# ---------- seeded GrabCut ----------
def grabcut_seeded(img: np.ndarray, click: tuple[int, int] | None = None, iters: int = 5) -> np.ndarray:
    h, w = img.shape[:2]
    m = _strip(h, w)
    cx, cy = (
        (w // 2, h // 2)
        if click is None
        else (int(np.clip(click[0], 0, w - 1)), int(np.clip(click[1], 0, h - 1)))
    )

    gc = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
    gc[:m] = gc[-m:] = cv2.GC_BGD
    gc[:, :m] = gc[:, -m:] = cv2.GC_BGD
    y0, y1 = max(0, cy - int(0.15 * h)), min(h, cy + int(0.15 * h))
    x0, x1 = max(0, cx - int(0.15 * w)), min(w, cx + int(0.15 * w))
    gc[y0:y1, x0:x1] = cv2.GC_PR_FGD
    if click is not None:
        cv2.circle(gc, (cx, cy), max(10, min(h, w) // 30), cv2.GC_FGD, -1)  # a tap = sure object

    cv2.grabCut(img, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), iters, cv2.GC_INIT_WITH_MASK)
    return np.where((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)


def grabcut_fast(img: np.ndarray, click: tuple[int, int] | None = None, max_side: int = 400) -> np.ndarray:
    """Run seeded GrabCut on a 400px downscaled image and resize the mask back."""
    s = min(1.0, max_side / max(img.shape[:2]))
    small = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1.0 else img
    ck = None if click is None else (int(click[0] * s), int(click[1] * s))
    m = grabcut_seeded(small, ck)
    if s < 1.0:
        m = (cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR) > 127).astype(np.uint8) * 255
    return m


# ---------- entry point ----------
def _pack(contour, blob, morphed, method, winner, confidence, entries) -> dict:
    return {
        "method": method,
        "mask": blob,
        "contour": contour,
        "bbox": tuple(int(v) for v in cv2.boundingRect(contour)),
        "mask_morphed": morphed,
        "confidence": float(confidence),
        "winner": winner,
        "candidates": entries,
    }


def localize_candidates(
    img: np.ndarray,
    click: tuple[int, int] | None = None,
    min_score: float = 0.45,
    blur_ksize: int = 5,
    morph_kernel: int = 15,
) -> dict:
    h, w = img.shape[:2]
    ranked = rank_candidates(build_candidates(img, blur_ksize, morph_kernel), (h, w))
    entries = [{"name": r["name"], "score": r["score"], "blob": r["blob"]} for r in ranked[:8]]

    if click is None and ranked and ranked[0]["score"] >= min_score:
        b = ranked[0]
        return _pack(b["contour"], b["blob"], b["mask"], f"CANDIDATE:{b['name']}", b["name"], b["score"], entries)

    # nothing convincing, or the user tapped the object -> fast seeded GrabCut
    gc_mask = _fill_holes(morph_cleanup(grabcut_fast(img, click), kernel_size=max(5, morph_kernel // 2)))
    cnts, _ = cv2.findContours(gc_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return {
            "method": "GRABCUT_SEEDED",
            "mask": gc_mask,
            "contour": None,
            "bbox": None,
            "mask_morphed": gc_mask,
            "confidence": 0.0,
            "winner": "grabcut_seeded",
            "candidates": entries,
        }
    c = max(cnts, key=cv2.contourArea)
    blob = np.zeros_like(gc_mask)
    cv2.drawContours(blob, [c], -1, 255, cv2.FILLED)
    score = object_score(c, h, w)
    entries.insert(0, {"name": "grabcut_seeded", "score": score, "blob": blob, "from_tap": click is not None})
    return _pack(c, blob, gc_mask, "GRABCUT_SEEDED", "grabcut_seeded", score, entries[:8])


# ---------- Vision Lab rendering ----------
def render_candidates_montage(entries: list[dict], winner: str, cell: int = 180, cols: int = 4) -> np.ndarray:
    tiles = []
    for e in entries[:8]:
        blob = e["blob"]
        s = cell / max(blob.shape[:2])
        small = cv2.resize(
            blob,
            (max(1, int(blob.shape[1] * s)), max(1, int(blob.shape[0] * s))),
            interpolation=cv2.INTER_AREA,
        )
        tile = np.zeros((cell, cell, 3), np.uint8)
        tile[: small.shape[0], : small.shape[1]] = cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)
        cv2.rectangle(tile, (0, 0), (cell, 22), (0, 0, 0), -1)
        label = f"{e['name']} {e['score']:.2f}" if e["score"] >= 0 else f"{e['name']} x"
        cv2.putText(tile, label, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        if e["name"] == winner:
            cv2.rectangle(tile, (0, 0), (cell - 1, cell - 1), TEAL_BGR, 5)
        tiles.append(tile)
    while len(tiles) % cols:
        tiles.append(np.zeros((cell, cell, 3), np.uint8))
    rows = [np.hstack(tiles[i : i + cols]) for i in range(0, len(tiles), cols)]
    return np.vstack(rows)
