#!/usr/bin/env python3
"""Build a FAISS index from the fashion catalog.

Usage:
    python ml/build_index.py [--batch-size N]

Reads data/metadata.csv, loads images from data/images/, computes Fashion-CLIP
image embeddings, and writes:
    data/index/fashion.index  — FAISS IndexFlatIP on L2-normalized vectors
    data/index/metadata_aligned.json — records aligned to embeddings
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from PIL import Image

try:
    from embedder import get_image_embeddings_batch
except ImportError:
    from ml.embedder import get_image_embeddings_batch

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
METADATA_CSV = ROOT / "data" / "metadata.csv"
IMAGES_DIR = ROOT / "data" / "images"
INDEX_DIR = ROOT / "data" / "index"
INDEX_FILE = INDEX_DIR / "fashion.index"
METADATA_FILE = INDEX_DIR / "metadata_aligned.json"

DIM = 512


def main(batch_size: int = 16) -> int:
    df = pd.read_csv(METADATA_CSV)
    images = []
    aligned_records = []

    for idx, row in df.iterrows():
        filename = row["filename"]
        img_path = IMAGES_DIR / filename
        try:
            img = Image.open(img_path).convert("RGB")
            images.append(img)
            aligned_records.append(row.to_dict())
            log.info(f"[{idx + 1}/{len(df)}] Loaded {filename}")
        except Exception as e:
            log.warning(f"[{idx + 1}/{len(df)}] Skipping {filename}: {e}")

    if not images:
        log.error("No images loaded!")
        return 1

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    index = faiss.IndexFlatIP(DIM)

    log.info(f"Computing embeddings in batches of {batch_size}...")
    for start in range(0, len(images), batch_size):
        end = min(start + batch_size, len(images))
        batch_imgs = images[start:end]
        batch_embs = get_image_embeddings_batch(batch_imgs)
        index.add(batch_embs)
        log.info(f"  Added embeddings {start}-{end - 1}")

    log.info(f"Writing FAISS index to {INDEX_FILE}")
    faiss.write_index(index, str(INDEX_FILE))

    log.info(f"Writing aligned metadata to {METADATA_FILE}")
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(aligned_records, f, indent=2, ensure_ascii=False)

    log.info(f"Index built: {index.ntotal} vectors, dim={index.d}, metric={index.metric_type} (IP)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build FAISS index from fashion catalog")
    parser.add_argument("--batch-size", type=int, default=8, help="Batch size for embedding computation")
    args = parser.parse_args()
    sys.exit(main(batch_size=args.batch_size))