"""Integration tests for FastAPI endpoints."""

from __future__ import annotations

import cv2
from fastapi.testclient import TestClient
import numpy as np

from app.main import app


def _png_bytes(shift: int = 0) -> bytes:
    img = np.full((320, 420, 3), 235, dtype=np.uint8)
    cv2.rectangle(img, (100 + shift, 60), (300 + shift, 260), (40, 80, 190), -1)
    cv2.putText(img, "LF2", (140 + shift, 170), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (255, 255, 255), 4)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_health_and_meta():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        m = client.get("/objects/meta")
        assert m.status_code == 200
        body = m.json()
        assert len(body["categories"]) > 0
        assert len(body["zones"]) > 0


def test_lab_segment_and_compare_endpoints():
    with TestClient(app) as client:
        r = client.post(
            "/lab/segment",
            files={"file": ("obj.png", _png_bytes(), "image/png")},
            data={"method": "OTSU", "morph_kernel": "15"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["method"] == "OTSU"
        assert len(data["steps"]) == 12

        c = client.post(
            "/lab/compare",
            files={
                "file_a": ("a.png", _png_bytes(0), "image/png"),
                "file_b": ("b.png", _png_bytes(20), "image/png"),
            },
            data={"method": "AUTO"},
        )
        assert c.status_code == 200
        cdata = c.json()
        assert "scores" in cdata
        assert cdata["match_image"].startswith("data:image/png;base64,")


def test_search_endpoint():
    with TestClient(app) as client:
        r = client.post(
            "/search",
            files={"file": ("query.png", _png_bytes(), "image/png")},
            data={"type": "found"},
        )
        assert r.status_code == 200
        assert "results" in r.json()
