#!/usr/bin/env python3
"""Fashion recommender pipeline: FAISS search + optional category filter + captioning."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import faiss
import numpy as np
from PIL import Image

from ml.captioner import generate_caption
from ml.embedder import get_image_embedding

ROOT = Path(__file__).resolve().parents[1]
INDEX_FILE = ROOT / "data" / "index" / "fashion.index"
METADATA_FILE = ROOT / "data" / "index" / "metadata_aligned.json"


class FashionRecommender:
    """Nearest-neighbor fashion recommendation over a FAISS index.

    Embeddings are L2-normalized so IndexFlatIP inner-product scores are
    cosine similarities in [0, 1]. When a category filter is given we
    over-fetch (top_k * oversample) so enough candidates survive filtering,
    then re-keep them sorted by similarity.
    """

    OVERSAMPLE = 20

    def __init__(self, index_path=INDEX_FILE, metadata_path=METADATA_FILE):
        self.index = faiss.read_index(str(index_path))
        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

    def recommend(
        self,
        image: Image.Image,
        top_k: int = 5,
        category: Optional[str] = None,
        include_caption: bool = True,
        text_query: Optional[str] = None,
    ) -> dict:
        """Return {"query_caption": str | None, "recommendations": [...]}.

        Each recommendation dict carries the aligned metadata fields plus
        "similarity" (cosine similarity to the query image).
        """
        query_emb = get_image_embedding(image).reshape(1, -1).astype(np.float32)

        k = top_k if category is None else min(top_k * self.OVERSAMPLE, self.index.ntotal)
        if k <= 0:
            k = self.index.ntotal

        scores, ids = self.index.search(query_emb, k)
        scores = scores[0]
        ids = ids[0]

        recommendations = []
        for score, rec_id in zip(scores, ids):
            if rec_id == -1:
                continue
            rec = dict(self.metadata[int(rec_id)])
            rec["similarity"] = round(float(score), 4)
            if category is not None and rec.get("category", "").lower() != category.lower():
                continue
            recommendations.append(rec)
            if len(recommendations) >= top_k:
                break

        if text_query:
            recommendations = self._hybrid_rerank(image, text_query, recommendations)

        query_caption = None
        if include_caption:
            try:
                query_caption = generate_caption(image)
            except Exception:
                query_caption = None

        return {"query_caption": query_caption, "recommendations": recommendations}

    def _hybrid_rerank(
        self, image: Image.Image, text_query: str, recommendations: list[dict]
    ) -> list[dict]:
        """Blend image-text similarity into image-image ranking."""
        try:
            from embedder import get_text_embedding

            text_emb = get_text_embedding(text_query)
            query_emb = get_image_embedding(image)

            for rec in recommendations:
                img_sim = float(rec["similarity"])
                text_sim = float(np.dot(query_emb, text_emb))
                rec["similarity"] = round(0.7 * img_sim + 0.3 * text_sim, 4)
            recommendations.sort(key=lambda r: r["similarity"], reverse=True)
        except Exception:
            pass
        return recommendations


if __name__ == "__main__":
    import time

    from PIL import Image

    rec = FashionRecommender()
    img = Image.open(ROOT / "data" / "images" / "red_dress.jpg").convert("RGB")

    t0 = time.time()
    result = rec.recommend(img, top_k=5, category=None, include_caption=True)
    dt = (time.time() - t0) * 1000

    print(f"query_caption: {result['query_caption']}")
    print(f"top-{len(result['recommendations'])} (in {dt:.1f} ms):")
    for i, r in enumerate(result["recommendations"], 1):
        print(f"  {i}. {r['title']} — {r['category']} ({r['color']}) — sim {r['similarity']:.4f} — ${r['price']}")

    t0 = time.time()
    result_cat = rec.recommend(img, top_k=5, category="dress", include_caption=True)
    dt = (time.time() - t0) * 1000
    print(f"\ncategory=dress (in {dt:.1f} ms):")
    for i, r in enumerate(result_cat["recommendations"], 1):
        print(f"  {i}. {r['title']} — {r['category']} — sim {r['similarity']:.4f}")

    print("\nrecommender smoke test OK")