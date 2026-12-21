"""Scientific evaluation script for Lost & Found Smart System v2.

Computes:
1. Segmentation benchmark across OTSU, KMEANS, CANNY, GRABCUT, WATERSHED (mean IoU, success@0.5, mean ms).
2. Matching metrics: Recall@1, Recall@3, Recall@5, MRR.
3. Ablation table (classical configurations 1 to 6).

Usage:
    cd backend
    python ../evaluation/evaluate.py --csv ../evaluation/ground_truth.csv --images ../evaluation/dataset
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
import time
import cv2

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from vision.features import (
    cosine_similarity,
    extract_cnn_embedding,
    extract_color_features,
    extract_orb,
    extract_shape_features,
    is_cnn_available,
)
from vision.localization import compute_iou, localize
from vision.matching import color_similarity, combine_scores, histogram_intersection, match_orb_ransac, shape_similarity
from vision.pipeline import analyze_image
from vision.preprocessing import preprocess


def load_ground_truth(csv_path: Path) -> list[dict]:
    rows = []
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not r.get("filename"):
                continue
            bbox = None
            if r.get("bbox_x") and r.get("bbox_y") and r.get("bbox_w") and r.get("bbox_h"):
                bbox = (int(r["bbox_x"]), int(r["bbox_y"]), int(r["bbox_w"]), int(r["bbox_h"]))
            rows.append(
                {
                    "filename": r["filename"],
                    "object_id": r.get("object_id", ""),
                    "category": r.get("category", ""),
                    "role": r.get("role", "query"),  # "ref" or "query"
                    "scenario": r.get("scenario", "default"),
                    "bbox": bbox,
                }
            )
    return rows


def evaluate_segmentations(rows: list[dict], images_dir: Path) -> None:
    methods = ["AUTO", "OTSU", "KMEANS", "CANNY", "GRABCUT", "WATERSHED"]
    annotated = [r for r in rows if r["bbox"] is not None]
    if not annotated:
        print("Aucune boîte annotée dans le CSV : comparatif de segmentation ignoré.")
        return

    print("\n=== 1. Comparatif des segmentations ===")
    print(f"{'Méthode':<12} {'IoU moyen':>10} {'Succès >=0.5':>14} {'Temps (ms)':>12}")
    for method in methods:
        ious = []
        times = []
        for r in annotated:
            img = cv2.imread(str(images_dir / r["filename"]))
            if img is None:
                continue
            t0 = time.perf_counter()
            prep = preprocess(img, max_side=800)
            loc = localize(prep["balanced"], method=method)
            times.append((time.perf_counter() - t0) * 1000.0)
            ious.append(compute_iou(loc["bbox"], r["bbox"]))
        if ious:
            mean_iou = sum(ious) / len(ious)
            succ = sum(1 for v in ious if v >= 0.5) / len(ious) * 100.0
            mean_ms = sum(times) / len(times)
            print(f"{method:<12} {mean_iou:>10.3f} {succ:>13.1f}% {mean_ms:>12.1f}")


def evaluate_ablation(rows: list[dict], images_dir: Path) -> None:
    refs = [r for r in rows if r["role"] == "ref"]
    queries = [r for r in rows if r["role"] == "query"]
    if not refs or not queries:
        print("\nPas assez d'entrées ref/query pour l'ablation matching.")
        return

    configs = [
        ("1. Couleur globale (sans masque)", False, False, False, False, False, False),
        ("2. Couleur sur masque", True, False, False, False, False, False),
        ("3. + Forme (Hu, solidité)", True, True, False, False, False, False),
        ("4. + ORB (bruts)", True, True, True, False, False, False),
        ("5. + RANSAC (inliers)", True, True, True, True, False, False),
        ("6. + Gray-World & CLAHE", True, True, True, True, True, False),
    ]
    if is_cnn_available():
        configs.append(("7. + Embeddings MobileNetV2", True, True, True, True, True, True))
    else:
        print("\n(Note: TensorFlow non installé — ligne 7 MobileNetV2 ignorée.)")

    print("\n=== 2. Étude d'ablation ===")
    print(f"{'Configuration':<34} {'R@1':>7} {'R@3':>7} {'R@5':>7} {'MRR':>7}")

    for name, use_mask, use_shape, use_orb, use_ransac, use_wb, use_cnn in configs:
        ref_feats = []
        for r in refs:
            img = cv2.imread(str(images_dir / r["filename"]))
            if img is None:
                continue
            prep = preprocess(img, max_side=800, white_balance=use_wb)
            loc = localize(prep["balanced"], method="AUTO") if use_mask else {"mask": None, "contour": None}
            ref_feats.append(
                {
                    "object_id": r["object_id"],
                    "color": extract_color_features(prep["balanced"], loc["mask"]),
                    "shape": extract_shape_features(loc["contour"], loc["mask"]) if use_shape else {},
                    "orb": extract_orb(prep["clahe_gray"] if use_wb else prep["gray"], loc["mask"]) if use_orb else None,
                    "cnn": extract_cnn_embedding(prep["resized"], loc["mask"]) if use_cnn else None,
                }
            )

        r1 = r3 = r5 = mrr = 0.0
        n_q = 0
        for q in queries:
            img = cv2.imread(str(images_dir / q["filename"]))
            if img is None:
                continue
            n_q += 1
            prep = preprocess(img, max_side=800, white_balance=use_wb)
            loc = localize(prep["balanced"], method="AUTO") if use_mask else {"mask": None, "contour": None}
            q_color = extract_color_features(prep["balanced"], loc["mask"])
            q_shape = extract_shape_features(loc["contour"], loc["mask"]) if use_shape else {}
            q_orb = extract_orb(prep["clahe_gray"] if use_wb else prep["gray"], loc["mask"]) if use_orb else None
            q_cnn = extract_cnn_embedding(prep["resized"], loc["mask"]) if use_cnn else None

            scores = []
            for rf in ref_feats:
                s_col = color_similarity(q_color, rf["color"]) if use_mask else histogram_intersection(
                    q_color["hsv_hist"], rf["color"]["hsv_hist"]
                )
                s_shp = shape_similarity(q_shape, rf["shape"]) if use_shape else 0.0
                s_orb = 0.0
                if use_orb and q_orb and rf["orb"]:
                    orb_res = match_orb_ransac(q_orb, rf["orb"])
                    s_orb = orb_res["score"] if use_ransac else min(1.0, orb_res["n_good"] / 25.0)
                s_cnn = cosine_similarity(q_cnn, rf["cnn"]) if use_cnn else 0.0
                total = (
                    s_col
                    + (0.5 * s_shp if use_shape else 0.0)
                    + (0.8 * s_orb if use_orb else 0.0)
                    + (0.6 * (s_cnn or 0.0) if use_cnn else 0.0)
                )
                scores.append((total, rf["object_id"]))

            scores.sort(key=lambda x: x[0], reverse=True)
            ranked_ids = [oid for _, oid in scores]
            if q["object_id"] in ranked_ids:
                rank = ranked_ids.index(q["object_id"]) + 1
                mrr += 1.0 / rank
                if rank <= 1:
                    r1 += 1
                if rank <= 3:
                    r3 += 1
                if rank <= 5:
                    r5 += 1

        if n_q > 0:
            print(f"{name:<34} {r1/n_q:>6.1%} {r3/n_q:>6.1%} {r5/n_q:>6.1%} {mrr/n_q:>7.3f}")


def evaluate_pairwise_distribution(rows: list[dict], images_dir: Path) -> None:
    """Print positive vs negative pair score means using the current scoring pipeline."""
    refs = [r for r in rows if r["role"] == "ref"]
    queries = [r for r in rows if r["role"] == "query"]
    if not refs or not queries:
        return

    pos_scores: list[float] = []
    neg_scores: list[float] = []

    analyzed_refs = []
    for r in refs:
        img = cv2.imread(str(images_dir / r["filename"]))
        if img is not None:
            analyzed_refs.append((r["object_id"], analyze_image(img, method="AUTO")))

    for q in queries:
        img = cv2.imread(str(images_dir / q["filename"]))
        if img is None:
            continue
        q_res = analyze_image(img, method="AUTO")
        for ref_id, r_res in analyzed_refs:
            s_col = color_similarity(q_res["features"]["color"], r_res["features"]["color"])
            s_shp = shape_similarity(q_res["features"]["shape"], r_res["features"]["shape"])
            orb_m = match_orb_ransac(q_res["features"]["orb"], r_res["features"]["orb"])
            comb = combine_scores(
                score_color=s_col,
                score_shape=s_shp,
                score_orb=orb_m["score"],
                kp_count_a=orb_m["kp_count_a"],
                kp_count_b=orb_m["kp_count_b"],
            )
            if q["object_id"] == ref_id:
                pos_scores.append(comb["score_percent"])
            else:
                neg_scores.append(comb["score_percent"])

    print("\n=== 3. Distribution des scores (paires positives vs négatives) ===")
    if pos_scores:
        print(f"Paires positives ({len(pos_scores)}) : moyenne = {sum(pos_scores)/len(pos_scores):.1f}%")
    if neg_scores:
        print(f"Paires négatives ({len(neg_scores)}) : moyenne = {sum(neg_scores)/len(neg_scores):.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Évaluation scientifique Lost & Found v2")
    parser.add_argument("--csv", type=Path, default=Path(__file__).parent / "ground_truth.csv")
    parser.add_argument("--images", type=Path, default=Path(__file__).parent / "dataset")
    args = parser.parse_args()

    if not args.csv.exists():
        print(f"Fichier introuvable : {args.csv}")
        return

    rows = load_ground_truth(args.csv)
    if not rows:
        print("Le fichier ground_truth.csv ne contient pas encore d'images.")
        return

    evaluate_segmentations(rows, args.images)
    evaluate_ablation(rows, args.images)
    evaluate_pairwise_distribution(rows, args.images)


if __name__ == "__main__":
    main()
