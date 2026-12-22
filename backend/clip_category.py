"""Offline CLIP routing for the v2 search screen, separate from the frozen scorer."""

import json
from functools import lru_cache
from pathlib import Path
from threading import Lock

import cv2
import numpy as np

from install_clip import FILES, MODEL_DIR, verified

# Include categories without any listings, and common distractors. Otherwise an
# absent object would always be forced into one of the categories on the board.
PROMPTS = {
    "montre": "a wristwatch with a dial and a wrist band",
    "telephone": "a cell phone or smartphone",
    "portefeuille": "a wallet or card holder",
    "cles": "a keyring with metal keys",
    "chargeur": "an electrical phone charger wall plug adapter",
    "lunettes": "a pair of eyeglasses or sunglasses",
    "ordinateur": "a laptop computer",
    "briquet": "a cigarette lighter",
    "ecouteurs": "earphones or earbuds",
    "souris": "a computer mouse",
    "carnet": "a paper notebook or spiral bound notepad",
    "bouteille": "a water bottle or flask",
    "sac_a_dos": "a backpack",
    "sac_de_sport": "a duffel bag or sports bag",
    "carte_etudiant": "a student identification card with a portrait",
    "other:clothing": "an item of clothing",
    "other:desk": "a table or a desk",
    "other:background": "an empty background without an object",
    "other:animal": "an animal",
    "other:person": "a person",
    "other:food": "food or fruit",
    "other:stationery": "a pen or pencil",
    "other:scene": "an outdoor scene",
    "other:shoes": "a pair of shoes",
}


def normalized(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


def select_category(similarities, gallery_scores):
    """Require clear text evidence or agreement with a visually close gallery category."""
    best, runner_up = np.argsort(similarities)[-2:][::-1]
    slug = tuple(PROMPTS)[best]
    if slug.startswith("other:") or similarities[best] < 0.23:
        return None
    if similarities[best] - similarities[runner_up] >= 0.015:
        return slug

    ranked = sorted(gallery_scores().items(), key=lambda pair: pair[1], reverse=True)
    if not ranked or ranked[0][1] < 0.70:
        return None
    candidate, score = ranked[0]
    margin = score - ranked[1][1] if len(ranked) > 1 else 0
    if candidate == slug and (margin >= 0.01 or score >= 0.85):
        return slug
    if candidate == tuple(PROMPTS)[runner_up] and score >= 0.80 and margin >= 0.08:
        return candidate
    return None


class Detector:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        for name, digest in FILES.items():
            if not verified(MODEL_DIR / name.split("/")[-1], digest):
                raise OSError(f"Missing or invalid model file {name}. Run install_clip.py.")
        cfg = json.loads((MODEL_DIR / "preprocessor_config.json").read_text())
        self.size = cfg["crop_size"]["width"]
        self.mean = np.array(cfg["image_mean"], dtype=np.float32)
        self.std = np.array(cfg["image_std"], dtype=np.float32)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3

        def session(kind):
            path = MODEL_DIR / f"{kind}_model_quantized.onnx"
            return ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])

        tokenizer = Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
        tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<|endoftext|>"))
        text = session("text")
        tokens = tokenizer.encode_batch([f"a photo of {label}." for label in PROMPTS.values()])
        inputs = {
            "input_ids": np.asarray([tok.ids for tok in tokens], dtype=np.int64),
            "attention_mask": np.asarray([tok.attention_mask for tok in tokens], dtype=np.int64),
        }
        self.labels = normalized(text.run(["text_embeds"], {i.name: inputs[i.name] for i in text.get_inputs()})[0])
        del text
        self.vision = session("vision")

    def embedding(self, bgr):
        # The center crop covers the subject. The full view preserves edges on portrait shots.
        h, w = bgr.shape[:2]
        side = min(h, w)
        x, y = (w - side) // 2, (h - side) // 2
        size = (self.size, self.size)
        views = np.stack([cv2.resize(view, size, interpolation=cv2.INTER_CUBIC)
                          for view in (bgr[y:y + side, x:x + side], bgr)])
        rgb = views[..., ::-1].astype(np.float32) / 255.0
        pixels = np.ascontiguousarray(((rgb - self.mean) / self.std).transpose(0, 3, 1, 2))
        vectors = self.vision.run(["image_embeds"], {"pixel_values": pixels})[0]
        return normalized(normalized(vectors).mean(axis=0))

    @lru_cache(maxsize=512)
    def reference(self, path, modified_ns):
        img = cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
        return self.embedding(img) if img is not None else None

    def classify(self, img, gallery):
        vector = self.embedding(img)

        def gallery_scores():
            scores = {}
            for slug, filename in gallery:
                if slug not in PROMPTS:
                    continue
                path = Path(filename)
                try:
                    ref = self.reference(path, path.stat().st_mtime_ns)
                except (OSError, cv2.error):
                    continue
                if ref is not None:
                    scores[slug] = max(scores.get(slug, -1.0), float(ref @ vector))
            return scores

        return select_category(self.labels @ vector, gallery_scores)


_lock = Lock()
_detector = None


def detect_category(img, gallery):
    global _detector
    with _lock:
        if _detector is None:
            _detector = Detector()
        return _detector.classify(img, gallery)
