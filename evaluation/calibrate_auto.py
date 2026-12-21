"""Calibration & timing check for candidate-based AUTO localization.

Runs all annotated images in evaluation/ground_truth.csv through AUTO
and prints winner, confidence score, IoU, and elapsed_ms so min_score can be
calibrated in the gap between correct and wrong winners.
"""

from __future__ import annotations

import csv
from pathlib import Path
import sys
import time
import cv2

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from vision.localization import compute_iou, localize
from vision.preprocessing import resize_max_side


def main():
    csv_path = Path(__file__).parent / "ground_truth.csv"
    images_dir = Path(__file__).parent / "dataset"
    if not csv_path.exists():
        print(f"Missing {csv_path}")
        return

    print(f"{'Image':<34} {'Winner':<22} {'Score':>7} {'IoU':>7} {'Time(ms)':>10}")
    print("-" * 85)

    times = []
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            fname = row.get("filename")
            if not fname:
                continue
            img = cv2.imread(str(images_dir / fname))
            if img is None:
                continue
            img800 = resize_max_side(img, 800)
            gt = None
            if row.get("bbox_x") and row.get("bbox_y") and row.get("bbox_w") and row.get("bbox_h"):
                gt = (int(row["bbox_x"]), int(row["bbox_y"]), int(row["bbox_w"]), int(row["bbox_h"]))

            t0 = time.perf_counter()
            res = localize(img800, method="AUTO")
            ms = (time.perf_counter() - t0) * 1000.0
            times.append(ms)

            iou = compute_iou(res["bbox"], gt) if (gt and res.get("bbox")) else 0.0
            conf = res.get("confidence", 0.0)
            winner = res.get("winner", res.get("method", "?"))
            print(f"{fname:<34} {winner:<22} {conf:>7.3f} {iou:>7.3f} {ms:>9.1f}")

    if times:
        print("-" * 85)
        print(f"Mean AUTO localization time: {sum(times)/len(times):.1f} ms (max {max(times):.1f} ms)")


if __name__ == "__main__":
    main()
