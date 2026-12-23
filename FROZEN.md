# Frozen Vision & Scoring Parameters (Pre-Held-Out Lock)

- **Freeze tag & commit**: `frozen-heldout-v1` (`34b87a7751a2838fc8900d4f10714ce82996a09b`)
- **Freeze timestamp**: `2026-12-21T01:05:00Z`
- **Calibration set**: 12 object pairs (24 photos), stored locally at the time of the freeze. These pairs were subsequently published as demo examples in `Photos/Found` and `Photos/Search`, together with one additional notebook pair. The independent held-out photos remain excluded.

## 1. Preprocessing & Quality
- `max_side = 800` px
- White balance: `gray_world_white_balance` enabled (`scale` clipped to `[0.5, 2.0]`)
- Blur check: Laplacian variance computed **on the 800 px resized image**, `blur_threshold = 80.0`
- Brightness bounds: `dark_threshold = 45.0`, `bright_threshold = 225.0`, `min_side = 200`

## 2. Localization (`AUTO` + `NEEDS_TAP`)
- Candidate scoring (`backend/vision/localization/candidates.py`):
  - `min_score = 0.45`, `blur_ksize = 5`, `morph_kernel = 15`
  - `object_score`: `0.03 < area_frac < 0.70`, `0.4 * center + 0.4 * solidity + 0.2 * min(frac / 0.15, 1.0) - (0.5 if touches else 0.0)`
  - Border edge density threshold for Canny candidate: `< 0.08`
- Seeded GrabCut (`grabcut_fast`): `max_side = 400`, `iters = 5`, `morph_kernel // 2`
- **`NEEDS_TAP` rule** (`backend/vision/localization/auto.py`):
  - No silent fallback to full-image Otsu.
  - Returns `status = "NEEDS_TAP"` if `contour is None`, `confidence <= 0.0`, or `bbox` area ratio is outside `[0.03, 0.90]`.
- **Tap protocol**:
  - Run `AUTO` first.
  - Apply a single tap `(rel_x, rel_y)` **only** when `NEEDS_TAP` fires, with the tap recorded in CSV before scoring.

## 3. Feature Extraction
- **Color** (`backend/vision/features/color.py`):
  - 39-bin masked HSV histogram (`12` hues × `3` saturations `s >= 35`, plus `3` achromatic bins black/gray/white)
  - Circular soft hue binning (`0.70 / 0.15 / 0.15` via `np.roll` over 12 hue bins)
  - CIE Lab moments (mean and std per channel)
- **Shape** (`backend/vision/features/shape.py`):
  - `aspect_ratio`, `extent`, `solidity`, `vertices`, log-scaled `hu_moments`
- **Local details** (`backend/vision/features/orb.py`):
  - Crop to `bbox`, upscale to `target_size = 400` px
  - Single CLAHE on grayscale (`clipLimit=2.0, tileGridSize=(8, 8)`) in `preprocessing.py`
  - Eroded interior mask (`_erode_interior_mask`, adaptive `k` up to 31 px)
  - `ORB_create(nfeatures=1000, fastThreshold=16)`, top `max_keypoints = 300` by response
  - Separate `extract_sift` (`max_keypoints=300`) used per-pair **only** when `count_a < 30 or count_b < 30` (never mix ORB and SIFT)

## 4. Matching & Scoring (Frozen Variant A)
- **Color similarity**: `0.6 * soft_hsv_intersection + 0.4 * lab_moments_similarity`
- **Shape similarity**: `0.30 * aspect_ratio_sim + 0.20 * extent_sim + 0.25 * solidity_sim + 0.25 * hu_sim`
- **Details similarity (`match_orb_ransac`)**:
  - Lowe ratio test `0.75`
  - 4-DOF similarity RANSAC: `cv2.estimateAffinePartial2D(..., method=cv2.RANSAC, ransacReprojThreshold=4.0)`
  - Guards: `n_inliers >= 4`, `n_distinct_areas >= 3` (16 px spatial cells), `0.5 < scale < 2.0`
  - `score_details = min(n_distinct_areas / 10.0, 1.0)`
- **Visual & global score**:
  - `S_visual = 0.45 * C + 0.20 * S + 0.35 * D` (always-on Details)
  - `S_final = 0.8 * S_visual + 0.1 * S_location + 0.1 * S_date`
- **Display levels** (`classify_score`, `compute_top1_margin`):
  - `hidden`: `< 30%`
  - Single-candidate margin rule: when only 1 candidate exists in the gallery, `margin_pts = score_pct - 30.0` (margin against the 30% hide floor); when `>= 2` candidates exist, `margin_pts = top1_pct - top2_pct`.
  - `strong`: `margin_pts >= 10.0 pts` **and** `score >= 45%`
  - `medium` ("À vérifier"): `>= 30%` otherwise
- **Category families** (`backend/vision/matching/filters.py`):
  - `sac`: `sac_a_dos`, `sac_de_sport`, `sac_a_main`, `sac`
  - `telephone`: `telephone`, `tablette`
  - `papiers`: `portefeuille`, `carte_etudiant`, `papiers`
  - `contenant`: `bouteille`, `gourde`
  - Separate singletons: `cles`, `chargeur`, `souris`, `ordinateur`, `ecouteurs`, `lunettes`, `montre`, `briquet`

## 5. Pre-Registered Held-Out Protocol & Claim
- **Primary metric**: Category-filtered object-level Recall@1 over all held-out queries, reported with its 95% Wilson CI against the chance level (`mean(1 / gallery_size)`), alongside MRR, mean gallery size, per-category rows, look-alike margins, `NEEDS_TAP` rate, and the `frozen-heldout-v1` commit verification.
- **No post-hoc tuning on held-out**: If the held-out numbers are low, they are reported as-is without modifying parameters or re-running on the same set. Any subsequent fix is treated as `v2` and requires a fresh held-out photo set.
