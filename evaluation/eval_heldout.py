"""Held-out evaluation script following the frozen protocol in FROZEN.md.

Protocol:
1. Populate evaluation/ground_truth_heldout.csv (photo, object_id, category, session).
   Use session='query' for the query photo and any other session label (e.g. 'gallery') for gallery photos.
2. Run AUTO localization check only (prints NEEDS_TAP photos, no scores):
       python evaluation/eval_heldout.py --photos-dir <DIR> --auto-only
3. Record tap points (rel_x, rel_y) for NEEDS_TAP photos in evaluation/heldout_taps.csv.
4. Run the single held-out evaluation (refuses to overwrite existing results):
       python evaluation/eval_heldout.py --photos-dir <DIR>
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import cv2

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from vision.features import extract_sift
from vision.matching import (
    classify_score,
    color_similarity,
    combine_scores,
    compute_top1_margin,
    match_orb_ransac,
    same_category_family,
    shape_similarity,
)
from vision.pipeline import analyze_image


def verify_freeze(tag: str = "frozen-heldout-v1") -> tuple[str, str]:
    """Verify HEAD and abort if backend/vision or backend/app differs from the freeze tag."""
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    diff_res = subprocess.run(
        ["git", "diff", "--quiet", tag, "--", "backend/vision", "backend/app"],
        cwd=ROOT,
    )
    dirty_res = subprocess.check_output(
        ["git", "status", "--porcelain", "--", "backend/vision", "backend/app"],
        cwd=ROOT,
        text=True,
    ).strip()
    if diff_res.returncode != 0 or dirty_res:
        raise RuntimeError(f"CODE CHANGED SINCE FREEZE ({tag}): HEAD={head}")
    msg = f"Commit check: HEAD={head} | matches {tag} (backend/vision, backend/app clean)"
    print(msg)
    return head, msg


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def load_ground_truth(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing ground truth CSV: {csv_path}")
    with csv_path.open("r", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("photo")]
    if not rows:
        raise ValueError(f"Ground truth CSV is empty: {csv_path}")
    return rows


def load_taps(csv_path: Path) -> dict[str, tuple[float, float]]:
    taps: dict[str, tuple[float, float]] = {}
    if not csv_path.exists():
        return taps
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("filename") and r.get("rel_x") and r.get("rel_y"):
                taps[r["filename"]] = (float(r["rel_x"]), float(r["rel_y"]))
    return taps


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
    return combine_scores(
        score_color=s_col,
        score_shape=s_shp,
        score_orb=orb_m["score"],
        kp_count_a=orb_m["kp_count_a"],
        kp_count_b=orb_m["kp_count_b"],
    )


def run_auto_only(rows: list[dict], photos_dir: Path) -> None:
    needs_tap: list[str] = []
    auto_ok = 0
    for r in rows:
        p = photos_dir / r["photo"]
        img = cv2.imread(str(p))
        if img is None:
            raise FileNotFoundError(f"Could not read photo: {p}")
        res = analyze_image(img, method="AUTO")
        if res["localization"].get("status") == "OK":
            auto_ok += 1
        else:
            needs_tap.append(r["photo"])

    print(f"AUTO localization: {auto_ok}/{len(rows)} OK")
    if needs_tap:
        print("NEEDS_TAP photos (record rel_x,rel_y in evaluation/heldout_taps.csv):")
        for name in needs_tap:
            print(f"  - {name}")
    else:
        print("No photos require a tap.")


def run_evaluation(
    rows: list[dict],
    photos_dir: Path,
    taps: dict[str, tuple[float, float]],
    out_txt: Path,
    out_json: Path,
    git_head: str,
    commit_check_line: str,
) -> None:
    if out_txt.exists() or out_json.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing held-out results ({out_txt.name} / {out_json.name}). "
            "Move or remove them deliberately before re-running."
        )

    gallery_by_obj: dict[str, list[dict]] = defaultdict(list)
    queries: list[dict] = []
    auto_ok = tap_ok = needs_tap_count = 0

    for r in rows:
        p = photos_dir / r["photo"]
        img = cv2.imread(str(p))
        if img is None:
            raise FileNotFoundError(f"Could not read photo: {p}")
        res = analyze_image(img, method="AUTO")
        loc = res["localization"]
        h, w = res["preprocessing"]["resized"].shape[:2]

        if loc.get("status") == "OK":
            auto_ok += 1
            tap_ok += 1
        else:
            needs_tap_count += 1
            if r["photo"] in taps:
                rx, ry = taps[r["photo"]]
                res = analyze_image(img, method="AUTO", click=(int(round(rx * w)), int(round(ry * h))))
                if res["localization"].get("status") == "OK":
                    tap_ok += 1

        entry = {"photo": r["photo"], "oid": r["object_id"], "category": r["category"], "session": r["session"], "res": res}
        if r["session"].strip().lower() == "query":
            queries.append(entry)
        else:
            gallery_by_obj[r["object_id"]].append(entry)

    lines: list[str] = [commit_check_line]
    needs_tap_rate = needs_tap_count / len(rows)
    lines.append(
        f"Localization: {auto_ok}/{len(rows)} automatic; {tap_ok}/{len(rows)} with tap; "
        f"NEEDS_TAP rate = {needs_tap_count}/{len(rows)} ({needs_tap_rate:.1%})."
    )

    r1_total = 0
    mrr_sum = 0.0
    gallery_sizes: list[int] = []
    cat_stats: dict[str, list[tuple[int, int]]] = defaultdict(list)
    margin_rows: list[dict] = []
    strong_total = strong_correct = 0

    for q in queries:
        obj_scores: list[tuple[float, str, str]] = []
        for oid, g_items in gallery_by_obj.items():
            g_cat = g_items[0]["category"]
            if not same_category_family(q["category"], g_cat):
                continue
            best_photo_score = -1.0
            best_photo_name = g_items[0]["photo"]
            for g in g_items:
                sc = score_pair(q["res"], g["res"])["score_percent"]
                if sc > best_photo_score:
                    best_photo_score = sc
                    best_photo_name = g["photo"]
            obj_scores.append((best_photo_score, oid, best_photo_name))

        obj_scores.sort(key=lambda x: x[0], reverse=True)
        g_size = len(obj_scores)
        gallery_sizes.append(g_size)
        rank = [x[1] for x in obj_scores].index(q["oid"]) + 1
        mrr_sum += 1.0 / rank
        if rank == 1:
            r1_total += 1
        cat_stats[q["category"]].append((rank, g_size))

        top1_s, top1_oid, top1_photo = obj_scores[0]
        margin = compute_top1_margin([x[0] for x in obj_scores])
        correct = top1_oid == q["oid"]
        lvl = classify_score(top1_s / 100.0, margin_pts=margin)["label"]
        if lvl == "strong":
            strong_total += 1
            if correct:
                strong_correct += 1
        margin_rows.append({
            "query": q["photo"],
            "category": q["category"],
            "gallery_size": g_size,
            "rank": rank,
            "top1_oid": top1_oid,
            "top1_photo": top1_photo,
            "score": top1_s,
            "margin": round(margin, 1),
            "correct": correct,
            "level": lvl,
        })

    n_q = len(queries)
    lo, hi = wilson_ci(r1_total, n_q)
    mean_gal = sum(gallery_sizes) / n_q
    chance = sum(1.0 / g for g in gallery_sizes) / n_q
    mrr = mrr_sum / n_q

    lines.append(f"\nHeadline Held-Out (Category-Filtered Object-Level, n={n_q}):")
    lines.append(f"  R@1 = {r1_total}/{n_q} ({r1_total/n_q:.1%}, 95% Wilson CI: {lo:.0%}-{hi:.0%}) | chance={chance:.1%} | mean_gal={mean_gal:.2f} | MRR={mrr:.3f}")

    lines.append("\nPer-Category Breakdown:")
    lines.append(f"  {'Category':<16} {'R@1':>8} {'Chance':>8} {'MeanGal':>8} {'MRR':>7}")
    for cat in sorted(cat_stats):
        items = cat_stats[cat]
        cr1 = sum(1 for rk, _ in items if rk == 1)
        cmrr = sum(1.0 / rk for rk, _ in items) / len(items)
        cgal = sum(gs for _, gs in items) / len(items)
        cchance = sum(1.0 / gs for _, gs in items) / len(items)
        lines.append(f"  {cat:<16} {cr1}/{len(items):>6} {cchance:>7.1%} {cgal:>8.2f} {cmrr:>7.3f}")

    lines.append("\nLook-Alike Margins (Rank-1 per Query):")
    lines.append(f"  {'Query':<20} {'Cat':<12} {'Top-1':<18} {'Score':>6} {'Margin':>7} {'Correct':>8} {'Level':<8}")
    for m in margin_rows:
        lines.append(
            f"  {m['query']:<20} {m['category']:<12} {m['top1_photo']:<18} {m['score']:>5.1f}% {m['margin']:>+6.1f} {str(m['correct']):>8} {m['level']:<8}"
        )
    lines.append(f"  Precision of 'strong': {strong_correct}/{strong_total}")

    report = "\n".join(lines)
    print(report)
    out_txt.write_text(report + "\n", encoding="utf-8")
    out_json.write_text(
        json.dumps(
            {
                "git_head": git_head,
                "freeze_tag": "frozen-heldout-v1",
                "freeze_verified": True,
                "needs_tap_count": needs_tap_count,
                "needs_tap_rate": round(needs_tap_rate, 4),
                "n_queries": n_q,
                "r1": r1_total,
                "ci_95": [round(lo, 4), round(hi, 4)],
                "chance_level": round(chance, 4),
                "mean_gallery_size": round(mean_gal, 3),
                "mrr": round(mrr, 4),
                "strong_correct": strong_correct,
                "strong_total": strong_total,
                "queries": margin_rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Held-out evaluation (frozen protocol).")
    parser.add_argument("--photos-dir", type=Path, required=True, help="Directory containing held-out photos.")
    parser.add_argument("--gt", type=Path, default=Path(__file__).parent / "ground_truth_heldout.csv")
    parser.add_argument("--taps", type=Path, default=Path(__file__).parent / "heldout_taps.csv")
    parser.add_argument("--auto-only", action="store_true", help="Check AUTO localization only (prints NEEDS_TAP, no scores).")
    args = parser.parse_args()

    git_head, commit_check_line = verify_freeze("frozen-heldout-v1")
    rows = load_ground_truth(args.gt)
    if args.auto_only:
        run_auto_only(rows, args.photos_dir)
    else:
        taps = load_taps(args.taps)
        out_txt = Path(__file__).parent / "heldout_results.txt"
        out_json = Path(__file__).parent / "heldout_results.json"
        run_evaluation(rows, args.photos_dir, taps, out_txt, out_json, git_head, commit_check_line)


if __name__ == "__main__":
    main()
