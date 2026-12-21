"""Score aggregation with smooth per-image texture gate and threshold labels."""

from __future__ import annotations

from datetime import date
import math
import numpy as np

DEFAULT_WEIGHTS = {
    "color": 0.45,
    "shape": 0.20,
    "orb": 0.35,
    "cnn": 0.10,
}


def compute_top1_margin(scores_pct: list[float], hide_floor_pct: float = 30.0) -> float:
    """Compute top-1 margin in percentage points.

    When >= 2 candidates exist, returns best minus second-best.
    When only 1 candidate exists, returns best minus the 30% hide floor.
    """
    if not scores_pct:
        return 0.0
    ordered = sorted(scores_pct, reverse=True)
    if len(ordered) >= 2:
        return ordered[0] - ordered[1]
    return ordered[0] - hide_floor_pct


def classify_score(score_0_1: float, margin_pts: float | None = None) -> dict:
    """Return display label and visibility flag.

    - Hide threshold lowered to 30% so valid low-texture matches aren't hidden.
    - When `margin_pts` (best minus second-best) is provided, `strong` requires >= 10 pts margin.
    """
    pct = round(score_0_1 * 100.0, 1)
    if pct < 30.0:
        return {"label": "hidden", "label_fr": "Masquée", "visible": False, "notify": False}
    if margin_pts is not None:
        if margin_pts >= 10.0 and pct >= 45.0:
            return {"label": "strong", "label_fr": "Piste forte", "visible": True, "notify": True}
        return {"label": "medium", "label_fr": "À vérifier", "visible": True, "notify": False}
    if pct >= 60.0:
        return {"label": "strong", "label_fr": "Piste forte", "visible": True, "notify": True}
    if pct >= 42.0:
        return {"label": "medium", "label_fr": "À vérifier", "visible": True, "notify": False}
    return {"label": "weak", "label_fr": "Possible", "visible": True, "notify": False}


def compute_location_score(zone_a: str | None, zone_b: str | None, adjacent: set[tuple[str, str]] | None = None) -> float:
    if not zone_a or not zone_b:
        return 0.5
    if zone_a == zone_b:
        return 1.0
    if adjacent and ((zone_a, zone_b) in adjacent or (zone_b, zone_a) in adjacent):
        return 0.5
    return 0.2


def compute_date_score(date_a: date | None, date_b: date | None, half_life_days: float = 14.0) -> float:
    if date_a is None or date_b is None:
        return 0.5
    diff = abs((date_b - date_a).days)
    return float(math.exp(-math.log(2) * diff / max(1.0, half_life_days)))


def combine_scores(
    score_color: float,
    score_shape: float,
    score_orb: float,
    kp_count_a: int,
    kp_count_b: int,
    tex_a: int | None = None,
    tex_b: int | None = None,
    score_cnn: float | None = None,
    score_location: float = 0.5,
    score_date: float = 0.5,
    margin_pts: float | None = None,
) -> dict:
    """Compute final visual and global similarity score (Frozen Variant A: 0.45 C / 0.20 S / 0.35 D)."""
    w_c = DEFAULT_WEIGHTS["color"]
    w_s = DEFAULT_WEIGHTS["shape"]
    w_d = DEFAULT_WEIGHTS["orb"]
    w_cnn = DEFAULT_WEIGHTS["cnn"] if score_cnn is not None else 0.0

    total_w = w_c + w_s + w_d + w_cnn
    norm_weights = {
        "color": w_c / total_w,
        "shape": w_s / total_w,
        "orb": w_d / total_w,
    }
    if score_cnn is not None:
        norm_weights["cnn"] = w_cnn / total_w

    visual = (
        w_c * score_color
        + w_s * score_shape
        + w_d * score_orb
        + w_cnn * (score_cnn or 0.0)
    ) / total_w

    final_score = 0.8 * visual + 0.1 * score_location + 0.1 * score_date
    meta = classify_score(final_score, margin_pts=margin_pts)

    return {
        "score_total": round(final_score, 4),
        "score_percent": round(final_score * 100.0, 1),
        "score_visual": round(visual, 4),
        "score_color": round(score_color, 4),
        "score_shape": round(score_shape, 4),
        "score_orb": round(score_orb, 4),
        "score_cnn": round(score_cnn, 4) if score_cnn is not None else None,
        "score_location": round(score_location, 4),
        "score_date": round(score_date, 4),
        "orb_used": True,
        "weights_used": {k: round(v, 3) for k, v in norm_weights.items()},
        **meta,
    }
