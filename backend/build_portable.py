"""Build a private, offline Windows x64 demo from this project's dedicated Python 3.12 venv."""

import argparse
import os
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from install_clip import MODEL_DIR, FILES, verified
from seed_demo import LISTINGS

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "Portable-Demo"
RUNTIME = DEST / "runtime"


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def runtime_libraries():
    # Include the installed x64 VC++ runtime used by the ONNX and OpenCV wheels.
    source = Path(os.environ["SystemRoot"]) / "System32"
    for name in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll"):
        copy(source / name, RUNTIME / name)


def runtime():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12) or sys.maxsize < 2**32:
        raise RuntimeError("Use the project's 64-bit Windows Python 3.12 environment")
    if Path(sys.prefix).resolve() != (ROOT / "backend/.venv").resolve():
        raise RuntimeError("Build from backend/.venv")
    base = Path(sys.base_prefix)
    for name in ("python.exe", "python3.dll", "python312.dll", "LICENSE.txt"):
        copy(base / name, RUNTIME / name)
    for file in (base / "DLLs").iterdir():
        if file.suffix in {".dll", ".pyd"} and not file.name.startswith(("_test", "tk", "tcl", "_tk")):
            copy(file, RUNTIME / "DLLs" / file.name)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "test", "tests", "idlelib",
                                    "ensurepip", "tkinter", "turtledemo", "venv", "site-packages")
    shutil.copytree(base / "Lib", RUNTIME / "Lib", dirs_exist_ok=True, ignore=ignore)
    print("Python runtime copied.", flush=True)
    packages = Path(sys.prefix) / "Lib/site-packages"
    skip = shutil.ignore_patterns("__pycache__", "*.pyc", "tests", "test", "pip", "pip-*",
                                  "*.whl", "*.log", "*.pth", "direct_url.json", ".env", "*.db")
    shutil.copytree(packages, RUNTIME / "Lib/site-packages", dirs_exist_ok=True, ignore=skip)
    (RUNTIME / "python312._pth").write_text(
        ".\nDLLs\nLib\nLib/site-packages\n../backend\nimport site\n", encoding="ascii")
    print("Dependencies copied.", flush=True)
    for name, digest in FILES.items():
        file = MODEL_DIR / Path(name).name
        if not verified(file, digest):
            raise RuntimeError(f"Run install_clip.py first ({name})")
        copy(file, DEST / "backend/.venv/clip-vit-base-patch32" / file.name)
    print("Verified model files copied.", flush=True)


def application(photos):
    # Bundle source and demonstration examples only. Do not export the live DB, .env or uploads.
    runtime_libraries()
    for folder in ("app", "vision"):
        for file in (ROOT / "backend" / folder).rglob("*.py"):
            copy(file, DEST / file.relative_to(ROOT))
    for name in ("install_clip.py", "clip_category.py", "search_v2.py", "seed_demo.py", "demo_server.py"):
        copy(ROOT / "backend" / name, DEST / "backend" / name)
    for file in (ROOT / "frontend/dist").rglob("*"):
        if file.is_file():
            copy(file, DEST / file.relative_to(ROOT))
    for font in ("figtree", "fraunces", "caveat"):
        copy(ROOT / "frontend/node_modules/@fontsource-variable" / font / "LICENSE",
             DEST / "Licenses" / f"{font}.txt")
    for name in ("START-DEMO.cmd", "DEMO.txt"):
        copy(ROOT / name, DEST / name)
    found = photos / "Found" if (photos / "Found").is_dir() else photos
    search = photos / "Search" if (photos / "Search").is_dir() else photos
    for reference, *_ in LISTINGS:
        query = reference.replace("1.jpeg", "2.jpeg").replace("keys2.jpeg", "keyss2.jpeg")
        copy(found / reference, DEST / "Photos/Found" / reference)
        copy(search / query, DEST / "Photos/Search" / query)
    print("Demo files and photo pairs copied.", flush=True)


def archive():
    with ZipFile(ROOT / "Lost-Found-Offline-Windows.zip", "w", ZIP_DEFLATED, compresslevel=2) as out:
        for file in DEST.rglob("*"):
            path = file.relative_to(DEST)
            if path.parts[0] == "frontend" and not (ROOT / path).is_file():
                continue
            if not file.is_file() or any(p in ("storage", "__pycache__") for p in path.parts):
                continue
            if file.name.startswith(".env") or file.suffix in {".db", ".log", ".pyc"}:
                continue
            out.write(file, Path("Lost-Found") / path)
    print("Archive ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photos-dir", type=Path, default=ROOT / "Photos")
    parser.add_argument("--step", choices=("runtime", "app", "zip", "all"), default="all")
    args = parser.parse_args()
    if args.step in ("runtime", "all"):
        runtime()
    if args.step in ("app", "all"):
        application(args.photos_dir)
    if args.step in ("zip", "all"):
        archive()
