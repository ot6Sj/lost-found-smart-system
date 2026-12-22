"""Single-process demo. Serve the built UI and API together, only on localhost."""

import argparse
import os
from pathlib import Path
import secrets
import threading
from urllib.request import urlopen
import webbrowser

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / "backend")
os.environ.setdefault("SECRET_KEY", secrets.token_hex(32))

from app.core.config import STORAGE_DIR
from search_v2 import app as api
from seed_demo import seed

site = FastAPI(lifespan=api.router.lifespan_context, docs_url=None, redoc_url=None, openapi_url=None)
site.mount("/api", api)
site.mount("/storage", StaticFiles(directory=STORAGE_DIR))
site.mount("/", StaticFiles(directory=ROOT / "frontend" / "dist", html=True))


def open_when_ready(url):
    import time
    for _ in range(60):
        try:
            with urlopen(url + "/api/health", timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except OSError:
            pass
        time.sleep(0.4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    photos = ROOT / "Photos/Found"
    if photos.is_dir():
        print("Preparing the local gallery...", flush=True)
        print(f"Added {seed(photos)} demo items.", flush=True)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Open {url} in a browser. Keep this window open during the demo.", flush=True)
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    uvicorn.run(site, host="127.0.0.1", port=args.port, loop="asyncio", http="h11")
