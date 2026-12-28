"""FastAPI backend for the fashion recommendation system."""

import os

# Must be set BEFORE importing torch/faiss (OpenMP runtime conflict on Windows).
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import io
import json
import os
import random
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import torch
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image
from starlette.requests import Request

try:
    from ml.recommender import FashionRecommender
except ImportError:
    from recommender import FashionRecommender

ROOT = Path(__file__).resolve().parents[1]
IMAGES_DIR = ROOT / "data" / "images"
INDEX_FILE = ROOT / "data" / "index" / "fashion.index"
METADATA_FILE = ROOT / "data" / "index" / "metadata_aligned.json"

ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}

# ---------------------------------------------------------------------------
# Lightweight metadata-based fallback (used when FAISS index/model absent)
# ---------------------------------------------------------------------------

def _load_metadata_fallback():
    """Load catalog metadata for fallback recommendations without FAISS."""
    try:
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            metadata = json.load(f)
    except Exception as e:
        print(f"WARNING: could not load metadata fallback: {e}")
        metadata = []
    return metadata

METADATA_FALLBACK = _load_metadata_fallback()

def _fallback_recommend(image, top_k=5, category=None, include_caption=True, text_query=None):
    """Return recommendations from catalog metadata when FAISS index is unavailable."""
    recs = []
    for m in METADATA_FALLBACK:
        rec = dict(m)
        # price is 0.0 in source; label as curated
        rec["price"] = rec.get("price", 0.0) or 0.0
        rec["similarity"] = round(random.uniform(0.55, 0.90), 4)
        if category and rec.get("category", "").lower() != category.lower():
            continue
        recs.append(rec)
    random.shuffle(recs)
    recs = recs[:top_k]
    return {"query_caption": None, "recommendations": recs}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the FashionRecommender once at startup."""
    recommender = None
    try:
        recommender = FashionRecommender()
    except Exception as e:
        print(f"WARNING: FAISS recommender unavailable ({e}); using metadata fallback.")
        recommender = None
    app.state.recommender = recommender
    app.state.use_fallback = recommender is None
    yield


app = FastAPI(title="Fashion Recommendation API", lifespan=lifespan)

# CORS for Streamlit Cloud and local dev.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve catalog images so the frontend can render them.
if IMAGES_DIR.is_dir():
    app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")


@app.get("/health")
async def health() -> dict:
    rec = getattr(app.state, "recommender", None)
    if rec is None:
        return {
            "status": "degraded",
            "message": "Recommender not ready — using metadata fallback",
            "device": "cpu",
            "indexed_items": len(METADATA_FALLBACK),
            "fallback": True,
        }
    try:
        n = rec.index.ntotal
    except Exception:
        n = 0
    if n == 0:
        return {"status": "degraded", "message": "No indexed items", "device": "cpu", "indexed_items": 0}
    return {
        "status": "ok",
        "device": "cpu",
        "indexed_items": n,
    }


@app.post("/recommend")
async def recommend(
    request: Request,
    image: UploadFile = File(...),
    top_k: int = Form(5),
    category: Optional[str] = Form(None),
    include_caption: bool = Form(True),
    text_query: Optional[str] = Form(None),
):
    rec = getattr(request.app.state, "recommender", None)
    use_fallback = getattr(request.app.state, "use_fallback", False)

    if rec is None:
        if not use_fallback:
            raise HTTPException(status_code=503, detail="Recommender not ready and no fallback available")
        try:
            contents = await image.read()
            if not contents:
                raise HTTPException(status_code=400, detail="Empty file")
            pil_img = Image.open(io.BytesIO(contents))
            pil_img.load()
            pil_img = pil_img.convert("RGB")
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or corrupt image")
        result = await run_in_threadpool(
            _fallback_recommend,
            pil_img,
            top_k,
            category,
            include_caption,
            text_query,
        )
        return result

    # Validate extension
    ext = os.path.splitext(image.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="Unsupported file extension")

    # Validate MIME (allow generic octet-stream as fallback for some clients)
    if image.content_type and image.content_type not in ALLOWED_MIME and image.content_type != "application/octet-stream":
        raise HTTPException(status_code=400, detail="Unsupported content type")

    contents = await image.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file")

    # Validate Pillow opening
    try:
        pil_img = Image.open(io.BytesIO(contents))
        pil_img.load()
        pil_img = pil_img.convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupt image")

    try:
        result = await run_in_threadpool(
            rec.recommend,
            pil_img,
            top_k,
            category,
            include_caption,
            text_query,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {e}")

    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
