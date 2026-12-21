"""Optional MobileNetV2 embedding extractor for v2/P3 similarity comparison.

Gracefully reports unavailability if TensorFlow/Keras is not installed, so the
classical OpenCV pipeline continues to work with zero heavy dependencies.
"""

from __future__ import annotations

import cv2
import numpy as np

_MODEL = None
_TF_AVAILABLE: bool | None = None


def is_cnn_available() -> bool:
    """Check whether TensorFlow/Keras can be imported."""
    global _TF_AVAILABLE
    if _TF_AVAILABLE is None:
        try:
            import tensorflow  # noqa: F401
            _TF_AVAILABLE = True
        except Exception:
            _TF_AVAILABLE = False
    return _TF_AVAILABLE


def _get_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    if not is_cnn_available():
        return None
    from tensorflow.keras.applications import MobileNetV2

    _MODEL = MobileNetV2(weights="imagenet", include_top=False, pooling="avg", input_shape=(224, 224, 3))
    return _MODEL


def extract_cnn_embedding(img_bgr: np.ndarray, mask: np.ndarray | None = None) -> list[float] | None:
    """Return L2-normalized 1280-D MobileNetV2 embedding, or None if unavailable."""
    model = _get_model()
    if model is None:
        return None

    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

    src = img_bgr
    if mask is not None:
        m = np.where(mask > 0, 255, 0).astype(np.uint8)
        src = cv2.bitwise_and(img_bgr, img_bgr, mask=m)

    rgb = cv2.cvtColor(src, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (224, 224), interpolation=cv2.INTER_AREA).astype(np.float32)
    batch = np.expand_dims(preprocess_input(resized), axis=0)
    vec = model.predict(batch, verbose=0).flatten().astype(np.float32)
    norm = float(np.linalg.norm(vec))
    if norm > 1e-8:
        vec = vec / norm
    return [round(float(v), 6) for v in vec]


def cosine_similarity(vec_a: list[float] | None, vec_b: list[float] | None) -> float | None:
    """Compute cosine similarity in [0, 1] between two embeddings, or None if missing."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return None
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom < 1e-8:
        return 0.0
    sim = float(np.dot(a, b) / denom)
    return float(np.clip((sim + 1.0) / 2.0, 0.0, 1.0))
