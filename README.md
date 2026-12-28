# Fashion Recommendation System (Image Feature + BLIP + Fashion-CLIP)

An end-to-end AI fashion recommendation app: users upload a clothing/outfit image, get visual descriptions via BLIP, and receive visually similar items from a catalog using Fashion-CLIP embeddings + FAISS vector search.

## Architecture

```
User Image
    │
    ╰─► FastAPI /recommend
            │
            ├─► ml/embedder.py  (Fashion-CLIP image/text embeddings, L2-normalized)
            │
            ├─► ml/captioner.py (BLIP image captioning, Salesforce/blip-image-captioning-base)
            │
            ├─► FAISS IndexFlatIP (cosine similarity via inner product on normalized vectors)
            │
            ├─► data/metadata_aligned.json (catalog records ↔ embedding rows)
            │
            ╰─► ml/recommender.py (recommend() with category/filter + hybrid re-ranking)
```

Optional text_query → hybrid re-ranking (0.7 image similarity + 0.3 text similarity).

## Folder Structure

```
fashion-recommender/
├── CLAUDE.md                    # Task-observer activation (if present)
├── README.md
├── requirements.txt             # Pinned ML + web deps
├── data/
│   ├── images/                  # Catalog images (.jpg)
│   ├── metadata.csv             # id,filename,title,category,color,gender,price
│   └── index/
│       ├── fashion.index        # FAISS IndexFlatIP (512-dim, inner product)
│       └── metadata_aligned.json # Records aligned to index rows
├── ml/
│   ├── __init__.py
│   ├── embedder.py              # get_image_embedding(), get_text_embedding(), get_image_embeddings_batch()
│   ├── captioner.py             # generate_caption()
│   ├── build_index.py           # --batch-size CLI
│   └── recommender.py           # FashionRecommender class
├── backend/
│   ├── __init__.py
│   └── main.py                  # FastAPI app (/health, /recommend, /images static)
├── frontend/
│   ├── __init__.py
│   └── app.py                   # Streamlit UI
└── scripts/
    └── create_dummy_catalog.py  # Generates 8 synthetic test images + metadata
```

## Setup & Installation (Windows CPU)

1. **Prereqs:** Python 3.10+ installed. Windows 10/11.

2. **Create virtual environment** (recommended):
   ```bash
   cd "fashion recommendation"
   python -m venv .venv
   .venv\Scripts\activate  # or just use system Python
   pip install --upgrade pip
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Fix OpenMP conflict on Windows** (required):
   - Set environment variable before any script that loads torch/faiss:
     ```bash
     set KMP_DUPLICATE_LIB_OK=TRUE
     ```
   - Or run with `setx KMP_DUPLICATE_LIB_OK TRUE` permanently.

## Run Commands

Open three terminals (or use tmux/ConEmu):

### Terminal 1 — Build the index (once, after catalog setup)
```bash
set KMP_DUPLICATE_LIB_OK=TRUE
python ml/build_index.py --batch-size 8
```

### Terminal 2 — Start the FastAPI backend
```bash
set KMP_DUPLICATE_LIB_OK=TRUE
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### Terminal 3 — Start the Streamlit frontend
```bash
set KMP_DUPLICATE_LIB_OK=TRUE
streamlit run frontend/app.py
```

Then open http://localhost:8501 in your browser.

## API Endpoints

### GET /health
Returns server health and index stats.

```bash
curl http://localhost:8000/health
```
Response:
```json
{"status": "ok", "device": "cpu", "indexed_items": 8}
```

### POST /recommend
Accepts multipart form with image + optional filters.

```bash
curl -X POST http://localhost:8000/recommend \
  -F "image=@data/images/red_dress.jpg" \
  -F "top_k=5" \
  -F "category=dress" \
  -F "include_caption=false"
```

Response:
```json
{
  "query_caption": "a red summer dress on a white background",
  "recommendations": [
    {"id":1,"filename":"red_dress.jpg","title":"Red Summer Dress","category":"dress","color":"red","gender":"women","price":59.99,"similarity":1.0},
    ...
  ]
}
```

### GET /images/{filename}
Serves catalog images for frontend rendering.

```bash
curl http://localhost:8000/images/red_dress.jpg -o dress.jpg
```

## Swapping in a Real Catalog

1. **Download a public dataset** (e.g., Kaggle Fashion Product Images, Myntra):
   ```bash
   # Place images in data/images/
   # Prepare metadata.csv with same columns: id,filename,title,category,color,gender,price
   ```

2. **Rebuild the index**:
   ```bash
   set KMP_DUPLICATE_LIB_OK=TRUE
   python ml/build_index.py --batch-size 32
   ```

3. **Verify**:
   ```bash
   curl http://localhost:8000/health
   ```

   Should reflect the new catalog size in `indexed_items`.

## Deployment Note

**Vercel is not suitable for direct deployment** of this project because the backend requires PyTorch, BLIP, Fashion-CLIP, and FAISS — heavy native/ML dependencies that are not supported in Vercel's serverless environment. Deploy the FastAPI backend on a persistent host (Render, Railway, EC2, etc.) and point the frontend `BACKEND_URL` at it via env var or `.streamlit/secrets.toml`.

## Known Limitations

- **CPU inference speed:** Fashion-CLIP + BLIP run on CPU; expect ~10-30s per recommendation on typical laptops. Enable CUDA (not installed in requirements.txt) for faster inference.
- **BLIP toggle:** By default `include_caption=false` for fast response. Enable "Generate BLIP Caption" in sidebar if descriptions are desired.
- **Dummy catalog:** `scripts/create_dummy_catalog.py` generates 8 synthetic colored images. Real fashion images from Kaggle/Myntra will give better recommendations.
- **OpenMP conflicts:** Windows requires `KMP_DUPLICATE_LIB_OK=TRUE` due to multiple OpenMP runtimes (torch + faiss) linking into the process.
- **Image serving:** Frontend loads images from `/images/{filename}` — if an image is missing, a warning appears instead of a broken layout.

## Development Notes

- Models are cached in `~/.cache/huggingface/hub/` after first download.
- FAISS index is flat (non-inverted) — fast for 8-10k items, consider HNSW or IVF for larger catalogs.
- Cosine similarity = inner product because embeddings are L2-normalized in `ml/embedder.py`.

---
🤖 Generated with [Claude Code](https://claude.com/claude-code)