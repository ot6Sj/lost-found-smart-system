"""Install verified CLIP weights once. Search never downloads models or sends photos upstream."""

import hashlib
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


MODEL_DIR = Path(__file__).resolve().parent / ".venv" / "clip-vit-base-patch32"
REVISION = "6b7c523703ae26e39be4b03774966f8571c7f523"
ROOT = f"https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/{REVISION}"
FILES = {
    "tokenizer.json": "f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd",
    "preprocessor_config.json": "6f638fb9401a6d6296feff533ee7efe657b787c49f954f82f5906b36ef2a1b1f",
    "onnx/vision_model_quantized.onnx": "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299",
    "onnx/text_model_quantized.onnx": "73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a",
}


def verified(path: Path, digest: str) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def install():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        target = MODEL_DIR / Path(name).name
        if not verified(target, digest):
            print(f"Downloading {name} ...", flush=True)
            with NamedTemporaryFile(dir=MODEL_DIR, delete=False) as tmp:
                pending = Path(tmp.name)
            try:
                with urlopen(f"{ROOT}/{name}", timeout=120) as response, pending.open("wb") as stream:
                    shutil.copyfileobj(response, stream)
                if not verified(pending, digest):
                    raise ValueError(f"Checksum mismatch for {name}")
                pending.replace(target)
            finally:
                pending.unlink(missing_ok=True)
        print(f"Verified {target.name}")


if __name__ == "__main__":
    install()
