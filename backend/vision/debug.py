"""Debug visualization helpers powering the Vision Lab page."""

from __future__ import annotations

import base64
import cv2
import numpy as np


def encode_png_data_url(img: np.ndarray, max_side: int = 800) -> str:
    """Encode an OpenCV image (gray or BGR) as a base64 PNG data URL."""
    h, w = img.shape[:2]
    longest = max(h, w)
    out = img
    if longest > max_side:
        scale = max_side / float(longest)
        out = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".png", out)
    if not ok:
        raise ValueError("Impossible d'encoder l'image en PNG.")
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def draw_contour_and_bbox(
    img: np.ndarray,
    contour: np.ndarray | None,
    bbox: tuple[int, int, int, int] | None,
    gt_bbox: tuple[int, int, int, int] | None = None,
) -> np.ndarray:
    """Draw detected contour (cyan), bounding box (emerald), and optional ground-truth box (amber)."""
    canvas = img.copy()
    if contour is not None and len(contour) >= 3:
        cv2.drawContours(canvas, [contour], -1, (255, 220, 0), 3)
    if bbox is not None:
        x, y, w, h = bbox
        cv2.rectangle(canvas, (x, y), (x + w, y + h), (40, 220, 120), 3)
        cv2.putText(canvas, "Pred", (x, max(18, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 220, 120), 2)
    if gt_bbox is not None:
        gx, gy, gw, gh = gt_bbox
        cv2.rectangle(canvas, (gx, gy), (gx + gw, gy + gh), (0, 180, 255), 2)
        cv2.putText(canvas, "GT", (gx, max(18, gy - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 180, 255), 2)
    return canvas


def apply_mask_cutout(img: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Apply binary mask to image leaving a pure black background."""
    m = np.where(mask > 0, 255, 0).astype(np.uint8)
    return cv2.bitwise_and(img, img, mask=m)


def draw_orb_keypoints(img: np.ndarray, keypoints: list) -> np.ndarray:
    """Render detected ORB keypoints on top of the image."""
    if not keypoints:
        return img.copy()
    return cv2.drawKeypoints(
        img,
        keypoints,
        None,
        color=(80, 255, 160),
        flags=cv2.DRAW_MATCHES_FLAGS_DRAW_RICH_KEYPOINTS,
    )


def render_hsv_histogram_chart(hsv_hist: list[float], width: int = 480, height: int = 200) -> np.ndarray:
    """Render a clean 39-bin HSV histogram chart (36 chromatic + 3 achromatic)."""
    canvas = np.full((height, width, 3), 24, dtype=np.uint8)
    if not hsv_hist:
        return canvas

    n = len(hsv_hist)
    max_val = max(hsv_hist) if max(hsv_hist) > 0 else 1.0
    pad_l, pad_r, pad_t, pad_b = 18, 12, 18, 28
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    bar_w = max(2, plot_w // max(1, n))

    for i, val in enumerate(hsv_hist):
        bh = int(round((val / max_val) * plot_h))
        x1 = pad_l + i * bar_w
        x2 = min(width - pad_r, x1 + max(1, bar_w - 2))
        y1 = pad_t + plot_h - bh
        y2 = pad_t + plot_h

        if i < 36:
            hue_idx = i // 3
            sat_idx = i % 3
            h_cv = int((hue_idx * 180) / 12 + 7) % 180
            s_cv = [90, 175, 255][sat_idx]
            hsv_px = np.uint8([[[h_cv, s_cv, 235]]])
            bgr_px = cv2.cvtColor(hsv_px, cv2.COLOR_HSV2BGR)[0, 0]
            color = (int(bgr_px[0]), int(bgr_px[1]), int(bgr_px[2]))
        else:
            achrom_colors = [(40, 40, 40), (135, 135, 135), (240, 240, 240)]
            color = achrom_colors[min(2, i - 36)]

        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness=cv2.FILLED)

    cv2.line(canvas, (pad_l, pad_t + plot_h), (width - pad_r, pad_t + plot_h), (90, 90, 100), 1)
    cv2.putText(canvas, "HSV (12H x 3S + N/G/B)", (pad_l, height - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 205, 215), 1)
    return canvas


def render_palette_swatch(palette: list[dict], width: int = 480, height: int = 72) -> np.ndarray:
    """Render proportional color swatch strip for K-means dominant colors."""
    canvas = np.full((height, width, 3), 24, dtype=np.uint8)
    x = 0
    for item in palette:
        r, g, b = item.get("rgb", [128, 128, 128])
        share = float(item.get("share", 0.33))
        seg_w = int(round(share * width))
        x2 = min(width, x + max(1, seg_w))
        cv2.rectangle(canvas, (x, 0), (x2, height - 22), (b, g, r), thickness=cv2.FILLED)
        label = f"{item.get('hex', '')} ({int(round(share * 100))}%)"
        cv2.putText(canvas, label, (x + 6, height - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (220, 225, 235), 1)
        x = x2
    return canvas


def render_match_visualization(
    img_a: np.ndarray,
    kp_a: list,
    bbox_a: tuple[int, int, int, int] | None,
    img_b: np.ndarray,
    kp_b: list,
    good_matches: list[dict],
    inlier_mask: list[int],
    homography: list[list[float]] | None,
) -> np.ndarray:
    """Side-by-side visualization: green inliers, red outliers, and projected contour from A onto B."""
    ha, wa = img_a.shape[:2]
    hb, wb = img_b.shape[:2]
    out_h = max(ha, hb)
    canvas = np.zeros((out_h, wa + wb, 3), dtype=np.uint8)
    canvas[:ha, :wa] = img_a
    canvas[:hb, wa : wa + wb] = img_b

    # Draw projected bounding box of object A onto image B if homography exists
    if homography is not None and bbox_a is not None:
        H = np.asarray(homography, dtype=np.float64)
        x, y, bw, bh = bbox_a
        corners = np.float32([[x, y], [x + bw, y], [x + bw, y + bh], [x, y + bh]]).reshape(-1, 1, 2)
        try:
            projected = cv2.perspectiveTransform(corners, H)
            pts = projected.reshape(-1, 2)
            pts[:, 0] += wa
            pts_int = np.int32(pts)
            # Only draw if projected polygon stays within reasonable bounds
            if np.all(np.isfinite(pts)) and np.max(np.abs(pts)) < 10000:
                cv2.polylines(canvas, [pts_int], True, (0, 255, 180), 3, cv2.LINE_AA)
        except cv2.error:
            pass

    # Draw outliers first (red), then inliers on top (green)
    for is_inlier, m in zip(inlier_mask, good_matches):
        if is_inlier:
            continue
        pa = kp_a[m["queryIdx"]].pt
        pb = kp_b[m["trainIdx"]].pt
        pt1 = (int(round(pa[0])), int(round(pa[1])))
        pt2 = (int(round(pb[0] + wa)), int(round(pb[1])))
        cv2.line(canvas, pt1, pt2, (60, 60, 235), 1, cv2.LINE_AA)
        cv2.circle(canvas, pt1, 3, (60, 60, 235), -1)
        cv2.circle(canvas, pt2, 3, (60, 60, 235), -1)

    for is_inlier, m in zip(inlier_mask, good_matches):
        if not is_inlier:
            continue
        pa = kp_a[m["queryIdx"]].pt
        pb = kp_b[m["trainIdx"]].pt
        pt1 = (int(round(pa[0])), int(round(pa[1])))
        pt2 = (int(round(pb[0] + wa)), int(round(pb[1])))
        cv2.line(canvas, pt1, pt2, (60, 235, 100), 2, cv2.LINE_AA)
        cv2.circle(canvas, pt1, 4, (60, 235, 100), -1)
        cv2.circle(canvas, pt2, 4, (60, 235, 100), -1)

    n_in = int(sum(inlier_mask))
    n_out = max(0, len(good_matches) - n_in)
    label = f"Inliers (vert): {n_in} | Rejetes (rouge): {n_out} | Total ratio-test: {len(good_matches)}"
    cv2.rectangle(canvas, (8, 8), (min(canvas.shape[1] - 8, 520), 34), (15, 20, 28), -1)
    cv2.putText(canvas, label, (16, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (235, 240, 245), 1, cv2.LINE_AA)
    return canvas
