"""Optional perceptual hash (dHash) for near-duplicate photo detection (P3)."""

from __future__ import annotations

import cv2
import numpy as np


def compute_dhash(img: np.ndarray, hash_size: int = 8) -> str:
    """Compute a difference hash (dHash) as a hex string."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = diff.flatten().astype(np.uint8)
    packed = np.packbits(bits)
    return packed.tobytes().hex()


def hamming_distance_hex(hash_a: str, hash_b: str) -> int:
    """Compute Hamming distance between two equal-length hex hashes."""
    if not hash_a or not hash_b or len(hash_a) != len(hash_b):
        return 64
    ba = bytes.fromhex(hash_a)
    bb = bytes.fromhex(hash_b)
    return sum((a ^ b).bit_count() for a, b in zip(ba, bb))
