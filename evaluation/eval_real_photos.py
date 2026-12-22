"""Calibration evaluation on a local directory of 12 photo pairs.

Runs:
1. Localization check: AUTO -> tap -> fallback drawn box for glasses1.jpeg.
2. Frozen Variant A (0.45 C / 0.20 S / 0.35 D) with tight category families.
3. Rank-1 display-level calibration (score, margin over 2nd best, precision of "strong").
4. 5-row ablation on the calibration set.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
import re
import sys
import cv2

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from vision.features import extract_color_features, extract_orb, extract_sift, extract_shape_features
from vision.localization import box_area_ratio, localize
from vision.matching import (
    classify_score,
    color_similarity,
    combine_scores,
    compute_top1_margin,
    histogram_intersection,
    match_orb_ransac,
    same_category_family,
    shape_similarity,
)
from vision.pipeline import analyze_image
from vision.preprocessing import preprocess

OBJECT_CATEGORY: dict[str, str] = {
    "charge": "chargeur",
    "glasses": "lunettes",
    "keys": "cles",
    "laptop": "ordinateur",
    "lighter": "briquet",
    "liziyat": "liziyat",
    "mouse": "souris",
    "phone": "telephone",
    "wallet": "portefeuille",
    "wallet2": "portefeuille",
    "watch": "montre",
    "watch2": "montre",
}


def parse_photo_meta(filename: str) -> tuple[str, str]:
    stem = Path(filename).stem
    m_under = re.match(r"^(.+)_([12])$", stem)
    if m_under:
        return m_under.group(1), ("ref" if m_under.group(2) == "1" else "query")
    m_end = re.match(r"^([a-zA-Z]+?)([12])$", stem)
    if m_end:
        oid = "keys" if m_end.group(1) == "keyss" else m_end.group(1)
        return oid, ("ref" if m_end.group(2) == "1" else "query")
    return stem, "query"


def load_taps(csv_path: Path) -> dict[str, tuple[float, float]]:
    taps: dict[str, tuple[float, float]] = {}
    if not csv_path.exists():
        return taps
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("filename"):
                taps[r["filename"]] = (float(r["rel_x"]), float(r["rel_y"]))
    return taps


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def compute_auc(pos: list[float], neg: list[float]) -> float:
    if not pos or not neg:
        return 0.0
    wins = sum(1.0 if p > n else (0.5 if p == n else 0.0) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def score_pair(q_res: dict, r_res: dict) -> dict:
    s_col = color_similarity(q_res["features"]["color"], r_res["features"]["color"])
    s_shp = shape_similarity(q_res["features"]["shape"], r_res["features"]["shape"])
    orb_q = q_res["features"]["orb"]
    orb_r = r_res["features"]["orb"]
    if orb_q["count"] < 30 or orb_r["count"] < 30:
        fa = q_res["features"]["sift"] or extract_sift(
            q_res["preprocessing"]["clahe_gray"], q_res["localization"]["mask"], bbox=q_res["localization"]["bbox"]
        )
        fb = r_res["features"]["sift"] or extract_sift(
            r_res["preprocessing"]["clahe_gray"], r_res["localization"]["mask"], bbox=r_res["localization"]["bbox"]
        )
    else:
        fa, fb = orb_q, orb_r
    orb_m = match_orb_ransac(fa, fb)
    comb = combine_scores(
        score_color=s_col,
        score_shape=s_shp,
        score_orb=orb_m["score"],
        kp_count_a=orb_m["kp_count_a"],
        kp_count_b=orb_m["kp_count_b"],
    )
    comb["areas"] = orb_m["n_distinct_areas"]
    return comb


def run_ablation(files: list[Path], taps: dict[str, tuple[float, float]]) -> None:
    print("\n=== 4. 5-Row Calibration Ablation (Unfiltered & Category-Filtered) ===")
    configs = [
        ("1. Global color (no mask)", False, False, False, False),
        ("2. Masked color", True, False, False, False),
        ("3. + Shape (Hu, solidity)", True, True, False, False),
        ("4. + ORB (4-DOF RANSAC cells)", True, True, True, False),
        ("5. + Gray-world white balance", True, True, True, True),
    ]

    # Pre-localize once with white_balance=True and white_balance=False so ablation isolates scoring
    print(f"{'Configuration':<32} {'Unfilt R@1':>11} {'Unfilt MRR':>11} {'Filt R@1':>10} {'Filt MRR':>9}")
    for name, use_mask, use_shape, use_orb, use_wb in configs:
        refs, queries = [], []
        for p in files:
            img = cv2.imread(str(p))
            if img is None:
                continue
            oid, role = parse_photo_meta(p.name)
            prep = preprocess(img, max_side=800, white_balance=use_wb)
            if use_mask:
                loc = localize(prep["balanced"], method="AUTO")
                if loc.get("status") == "NEEDS_TAP" and p.name in taps:
                    h, w = prep["resized"].shape[:2]
                    rx, ry = taps[p.name]
                    loc = localize(prep["balanced"], method="AUTO", click=(int(rx * w), int(ry * h)))
                    if loc.get("status") == "NEEDS_TAP" and p.name == "glasses1.jpeg":
                        loc = localize(prep["balanced"], method="GRABCUT", bbox=(35, 340, 380, 140))
            else:
                loc = {"mask": None, "contour": None, "bbox": None}

            feats = {
                "oid": oid,
                "color": extract_color_features(prep["balanced"], loc["mask"]),
                "shape": extract_shape_features(loc["contour"], loc["mask"]) if use_shape else {},
                "orb": extract_orb(prep["clahe_gray"], loc["mask"], bbox=loc["bbox"], raw_gray=prep["gray"]) if use_orb else None,
            }
            (refs if role == "ref" else queries).append(feats)

        for filt in (False, True):
            r1 = 0
            mrr = 0.0
            for q in queries:
                q_cat = OBJECT_CATEGORY.get(q["oid"], q["oid"])
                ranked = []
                for r in refs:
                    r_cat = OBJECT_CATEGORY.get(r["oid"], r["oid"])
                    if filt and not same_category_family(q_cat, r_cat):
                        continue
                    s_col = color_similarity(q["color"], r["color"]) if use_mask else histogram_intersection(
                        q["color"]["hsv_hist"], r["color"]["hsv_hist"]
                    )
                    s_shp = shape_similarity(q["shape"], r["shape"]) if use_shape else 0.0
                    s_orb = match_orb_ransac(q["orb"], r["orb"])["score"] if use_orb else 0.0
                    if use_orb:
                        sc = 0.45 * s_col + 0.20 * s_shp + 0.35 * s_orb
                    elif use_shape:
                        sc = (0.45 * s_col + 0.20 * s_shp) / 0.65
                    else:
                        sc = s_col
                    ranked.append((sc, r["oid"]))
                ranked.sort(key=lambda x: x[0], reverse=True)
                rank = [x[1] for x in ranked].index(q["oid"]) + 1
                mrr += 1.0 / rank
                if rank == 1:
                    r1 += 1
            if not filt:
                u_r1, u_mrr = f"{r1}/{len(queries)}", mrr / len(queries)
            else:
                f_r1, f_mrr = f"{r1}/{len(queries)}", mrr / len(queries)
        print(f"{name:<32} {u_r1:>11} {u_mrr:>11.3f} {f_r1:>10} {f_mrr:>9.3f}")


def main():
    parser = argparse.ArgumentParser(description="Evaluate the local calibration pairs.")
    parser.add_argument(
        "--photos-dir", type=Path, default=Path.home() / "Pictures" / "test",
        help="Folder containing the calibration JPEGs (default: %(default)s)",
    )
    photos_dir = parser.parse_args().photos_dir
    taps = load_taps(Path(__file__).parent / "real_taps.csv")
    files = sorted(photos_dir.glob("*.jpeg"))
    if not files:
        parser.error(f"No .jpeg files found in {photos_dir}. Use --photos-dir to select a folder.")

    analyzed = []
    auto_ok = 0
    tap_ok = 0
    box_ok = 0
    for p in files:
        img = cv2.imread(str(p))
        if img is None:
            continue
        oid, role = parse_photo_meta(p.name)
        res = analyze_image(img, method="AUTO")
        loc = res["localization"]
        h, w = res["preprocessing"]["resized"].shape[:2]

        if loc.get("status") == "OK":
            auto_ok += 1
            tap_ok += 1
            box_ok += 1
        elif p.name in taps:
            rx, ry = taps[p.name]
            res = analyze_image(img, method="AUTO", click=(int(round(rx * w)), int(round(ry * h))))
            loc = res["localization"]
            if loc.get("status") == "OK":
                tap_ok += 1
                box_ok += 1
            elif p.name == "glasses1.jpeg":
                # Fallback drawn rectangle tier on glasses1.jpeg
                res = analyze_image(img, method="GRABCUT", bbox=(35, 340, 380, 140))
                loc = res["localization"]
                area_pct = box_area_ratio(loc["bbox"], (h, w)) * 100.0 if loc.get("bbox") else 0.0
                print(f"[DRAWN BOX FALLBACK] glasses1.jpeg -> method={loc.get('method')} area={area_pct:.1f}% bbox={loc.get('bbox')}")
                if loc.get("contour") is not None and 3.0 <= area_pct <= 90.0:
                    box_ok += 1

        analyzed.append({"file": p.name, "oid": oid, "role": role, "res": res})

    print(f"\nLocalization: {auto_ok}/24 automatic; {tap_ok}/24 with one tap; {box_ok}/24 with tap or drawn box.\n")

    refs = [a for a in analyzed if a["role"] == "ref"]
    queries = [a for a in analyzed if a["role"] == "query"]

    print("=== 1. Unfiltered & Category-Filtered Metrics (Frozen Variant A + Tight Families) ===")
    for label, filt, excl in [
        ("Category-filtered (all 12)", True, set()),
        ("Category-filtered (excl. mouse, n=11)", True, {"mouse"}),
        ("Unfiltered (all 12)", False, set()),
    ]:
        pos, neg = [], []
        r1 = r3 = 0
        mrr = 0.0
        gallery_sizes: list[int] = []
        nontriv_total = nontriv_r1 = 0
        per_query_rows: list[tuple[str, int, int, float, float, str]] = []
        active_q = [q for q in queries if q["oid"] not in excl]
        for q in active_q:
            q_cat = OBJECT_CATEGORY.get(q["oid"], q["oid"])
            ranked = []
            for r in refs:
                if r["oid"] in excl:
                    continue
                r_cat = OBJECT_CATEGORY.get(r["oid"], r["oid"])
                if filt and not same_category_family(q_cat, r_cat):
                    continue
                comb = score_pair(q["res"], r["res"])
                ranked.append((comb["score_percent"], r["oid"], r["file"]))
                (pos if r["oid"] == q["oid"] else neg).append(comb["score_percent"])
            ranked.sort(key=lambda x: x[0], reverse=True)
            g_size = len(ranked)
            gallery_sizes.append(g_size)
            rank = [x[1] for x in ranked].index(q["oid"]) + 1
            mrr += 1.0 / rank
            if rank == 1:
                r1 += 1
            if rank <= 3:
                r3 += 1
            if g_size > 1:
                nontriv_total += 1
                if rank == 1:
                    nontriv_r1 += 1
            margin = compute_top1_margin([x[0] for x in ranked])
            per_query_rows.append((q["file"], g_size, rank, ranked[0][0], margin, ranked[0][2]))
        lo, hi = wilson_ci(r1, len(active_q))
        mean_gal = sum(gallery_sizes) / len(gallery_sizes)
        chance = sum(1.0 / g for g in gallery_sizes) / len(gallery_sizes)
        auc_str = f" | AUC={compute_auc(pos, neg):.3f}" if not filt else ""
        print(
            f"{label:<36} | R@1={r1}/{len(active_q)} ({lo:.0%}-{hi:.0%}) | R@3={r3}/{len(active_q)} "
            f"| MRR={mrr/len(active_q):.3f} | mean_gal={mean_gal:.2f} | chance={chance:.1%}{auc_str}"
        )
        if filt and not excl:
            print(
                f"  -> Non-trivial filtered queries (gallery > 1): "
                f"true match outranked every same-category distractor in {nontriv_r1}/{nontriv_total} queries."
            )
            print(f"  {'Query':<16} {'Gallery':>7} {'Rank':>5} {'Top-1':<16} {'Score':>6} {'Margin':>7}")
            for qf, gs, rk, sc, mg, t1 in per_query_rows:
                tag = " (non-trivial)" if gs > 1 else ""
                print(f"  {qf:<16} {gs:>7} {rk:>5} {t1:<16} {sc:>5.1f}% {mg:>+6.1f}{tag}")

    print("\n=== 2. Rank-1 Display-Level Calibration (Unfiltered, n=12) ===")
    print(f"{'Query':<16} {'Top-1':<16} {'Score':>6} {'Margin':>7} {'Correct':>8} {'Level':<10}")
    print("-" * 68)
    strong_total = strong_correct = 0
    for q in queries:
        ranked = sorted(
            [(score_pair(q["res"], r["res"])["score_percent"], r["oid"], r["file"]) for r in refs],
            key=lambda x: x[0],
            reverse=True,
        )
        top1_s, top1_oid, top1_f = ranked[0]
        margin = compute_top1_margin([x[0] for x in ranked])
        correct = top1_oid == q["oid"]
        lvl = classify_score(top1_s / 100.0, margin_pts=margin)["label"]
        if lvl == "strong":
            strong_total += 1
            if correct:
                strong_correct += 1
        print(f"{q['file']:<16} {top1_f:<16} {top1_s:>5.1f}% {margin:>+6.1f} {str(correct):>8} {lvl:<10}")
    print(f"Precision of 'strong' (margin>=10 & score>=45%): {strong_correct}/{strong_total}")

    run_ablation(files, taps)


if __name__ == "__main__":
    main()
