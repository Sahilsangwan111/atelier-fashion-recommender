"""FastAPI backend for the fashion recommendation system."""

import os

# Must be set BEFORE importing torch/faiss (OpenMP runtime conflict on Windows).
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import io
from contextlib import asynccontextmanager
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES_DIR = os.path.join(ROOT, "data", "images")
INDEX_FILE = os.path.join(ROOT, "data", "index", "fashion.index")

ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the FashionRecommender once at startup."""
    recommender = None
    try:
        recommender = FashionRecommender()
    except Exception as e:
        print(f"WARNING: failed to load recommender: {e}")
        recommender = None
    app.state.recommender = recommender
    yield
    # cleanup (none required)


app = FastAPI(title="Fashion Recommendation API", lifespan=lifespan)

# CORS for local Streamlit (port 8501) and general local dev.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve catalog images so the frontend can render them.
if os.path.isdir(IMAGES_DIR):
    app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")


@app.get("/health")
async def health() -> dict:
    rec = getattr(app.state, "recommender", None)
    if rec is None:
        return {"status": "degraded", "message": "Recommender not ready", "device": "cpu", "indexed_items": 0}
    try:
        n = rec.index.ntotal
    except Exception:
        n = 0
    if n == 0:
        return {"status": "degraded", "message": "No indexed items", "device": "cuda" if torch.cuda.is_available() else "cpu", "indexed_items": 0}
    return {
        "status": "ok",
        "device": "cuda" if torch.cuda.is_available() else "cpu",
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
    if rec is None:
        raise HTTPException(status_code=503, detail="Recommender not ready")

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
