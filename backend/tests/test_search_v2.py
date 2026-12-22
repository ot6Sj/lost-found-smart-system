"""Routing checks that do not require model downloads or the private photo set."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
import asyncio

import cv2
from fastapi import UploadFile
import numpy as np
import pytest

import search_v2
from clip_category import PROMPTS, select_category


def similarities(**scores):
    return np.array([scores.get(key, 0.0) for key in PROMPTS])


def test_clear_category_does_not_scan_gallery():
    gallery = Mock(side_effect=AssertionError("Unexpected gallery scan"))
    assert select_category(similarities(montre=0.32, telephone=0.25), gallery) == "montre"


def test_ambiguous_query_requires_evidence():
    close = similarities(montre=0.28, telephone=0.275)
    assert select_category(close, lambda: {}) is None
    assert select_category(close, lambda: {"montre": .76, "telephone": .759}) is None
    assert select_category(close, lambda: {"montre": .88, "telephone": .67}) == "montre"
    assert select_category(close, lambda: {"carnet": .92}) is None


def test_out_of_scope_queries_are_not_forced_into_a_category():
    for scores in ({"other:background": .35}, {"montre": .13}):
        assert select_category(similarities(**scores), lambda: {"montre": .97}) is None


@pytest.mark.parametrize("decision", ["montre", None, "absent", "offline"])
def test_search_is_always_category_scoped(monkeypatch, decision):
    db = Mock()
    db.execute.return_value = [("montre", str(search_v2.UPLOADS_DIR / "mock.jpg"))]
    db.scalar.return_value = None if decision == "absent" else SimpleNamespace(slug="montre", name="Montre")
    detect = Mock(return_value=decision)
    if decision == "offline":
        detect.side_effect = FileNotFoundError("missing model")
    monkeypatch.setattr(search_v2, "detect_category", detect)
    search = AsyncMock(return_value={"results": [
        {"object": {"category_slug": "montre"}},
        {"object": {"category_slug": "telephone"}},
    ]})
    monkeypatch.setattr(search_v2, "search_by_photo", search)
    image = cv2.imencode(".png", np.zeros((256, 256, 3), np.uint8))[1].tobytes()
    upload = UploadFile(file=BytesIO(image), filename="example.png")
    response = asyncio.run(search_v2.automatic_search(file=upload, type="found", method="AUTO", db=db))
    if decision == "montre":
        search.assert_awaited_once_with(file=upload, type="found", category_slug="montre", method="AUTO", db=db)
        assert response["results"] == [{"object": {"category_slug": "montre"}}]
    else:
        search.assert_not_awaited()
        assert response["results"] == []
        assert response["reason"] == {None: "uncertain", "offline": "unavailable", "absent": "absent"}[decision]
