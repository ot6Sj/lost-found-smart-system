"""Build a starter multi-scenario evaluation dataset from the sample photos in dataset/.

Creates query variants (yellow lighting cast, rotation, slight blur, low contrast,
shifted framing) and writes accurate ground_truth.csv bounding boxes in 800px space.
"""

from __future__ import annotations

import csv
from pathlib import Path
import sys
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from vision.localization import localize
from vision.preprocessing import resize_max_side

DATASET_DIR = Path(__file__).resolve().parent / "dataset"
GT_CSV = Path(__file__).resolve().parent / "ground_truth.csv"


def _apply_yellow_light(img: np.ndarray) -> np.ndarray:
    out = img.astype(np.float32)
    out[:, :, 0] *= 0.65  # reduce blue
    out[:, :, 1] *= 1.02  # slight green
    out[:, :, 2] *= 1.18  # boost red (warm tungsten cast)
    return np.clip(out, 0, 255).astype(np.uint8)


def _apply_rotation(img: np.ndarray, angle: float = 12.0) -> np.ndarray:
    h, w = img.shape[:2]
    center = (w / 2.0, h / 2.0)
    M = cv2.getRotationMatrix2D(center, angle, 0.92)
    border = tuple(int(c) for c in np.median(img[0, :], axis=0))
    return cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_CONSTANT, borderValue=border)


def _apply_blur(img: np.ndarray) -> np.ndarray:
    return cv2.GaussianBlur(img, (11, 11), 2.5)


def _apply_dim(img: np.ndarray) -> np.ndarray:
    return np.clip(img.astype(np.float32) * 0.62, 0, 255).astype(np.uint8)


def _apply_shift_crop(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    dx = int(w * 0.08)
    dy = int(h * 0.06)
    cropped = img[dy : h - dy // 2, dx : w - dx // 2]
    return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_AREA)


def main():
    refs = [
        ("sac_01_ref1.jpg", "sac_01", "sac_a_dos"),
        ("bouteille_01_ref1.jpg", "bouteille_01", "bouteille"),
    ]

    variants = [
        ("lumiere_jaune", _apply_yellow_light),
        ("angle_diff", lambda im: _apply_rotation(im, 14.0)),
        ("flou", _apply_blur),
        ("sombre", _apply_dim),
        ("recadre", _apply_shift_crop),
    ]

    rows = []
    for filename, object_id, category in refs:
        src_path = DATASET_DIR / filename
        if not src_path.exists():
            print(f"Skipping missing sample: {src_path}")
            continue

        img = cv2.imread(str(src_path))
        if img is None:
            print(f"Could not read: {src_path}")
            continue

        img800 = resize_max_side(img, 800)
        cv2.imwrite(str(src_path), img800)
        loc_ref = localize(img800, method="GRABCUT")
        x, y, w, h = loc_ref["bbox"]
        rows.append(
            {
                "filename": filename,
                "object_id": object_id,
                "category": category,
                "role": "ref",
                "scenario": "fond_uni",
                "bbox_x": x,
                "bbox_y": y,
                "bbox_w": w,
                "bbox_h": h,
            }
        )

        for idx, (scenario, fn) in enumerate(variants, start=1):
            out_name = f"{object_id}_q{idx}_{scenario}.jpg"
            out_img = fn(img800)
            cv2.imwrite(str(DATASET_DIR / out_name), out_img)
            loc_q = localize(out_img, method="GRABCUT")
            qx, qy, qw, qh = loc_q["bbox"]
            rows.append(
                {
                    "filename": out_name,
                    "object_id": object_id,
                    "category": category,
                    "role": "query",
                    "scenario": scenario,
                    "bbox_x": qx,
                    "bbox_y": qy,
                    "bbox_w": qw,
                    "bbox_h": qh,
                }
            )

    fieldnames = ["filename", "object_id", "category", "role", "scenario", "bbox_x", "bbox_y", "bbox_w", "bbox_h"]
    with GT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows in {GT_CSV}")


if __name__ == "__main__":
    main()
