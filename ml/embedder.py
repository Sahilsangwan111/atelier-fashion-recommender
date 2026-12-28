"""Fashion-CLIP image & text embeddings.

Loads ``patrickjohncyh/fashion-clip`` once as a module singleton and
auto-detects CUDA vs CPU (CPU-friendly on torch 2.7.0+cpu).

All embeddings are float32, L2-normalized so cosine similarity == dot product.
"""

from __future__ import annotations

from typing import List

import numpy as np
import torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

MODEL_NAME = "patrickjohncyh/fashion-clip"

_DEVICE = None
_MODEL = None
_PROCESSOR = None


def _device() -> torch.device:
    global _DEVICE
    if _DEVICE is None:
        _DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return _DEVICE


def _load():
    """Lazy-load the Fashion-CLIP model + processor (singleton)."""
    global _MODEL, _PROCESSOR
    if _MODEL is None:
        _PROCESSOR = AutoProcessor.from_pretrained(MODEL_NAME)
        _MODEL = AutoModel.from_pretrained(MODEL_NAME).to(_device()).eval()
    return _MODEL, _PROCESSOR


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=-1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return vectors / norms


def _pool(feats) -> torch.Tensor:
    """Extract the pooled embedding tensor from model output.

    Fashion-CLIP (a CLIPModel) returns BaseModelOutputWithPooling from
    get_image_features / get_text_features, whose pooled embedding lives
    under .image_embeds / .text_embeds (alias of .pooler_output).
    """
    if hasattr(feats, "image_embeds"):
        return feats.image_embeds
    if hasattr(feats, "text_embeds"):
        return feats.text_embeds
    if hasattr(feats, "pooler_output"):
        return feats.pooler_output
    return feats


def get_image_embedding(image: Image.Image) -> np.ndarray:
    """L2-normalized float32 embedding for a single PIL image (shape: (512,))."""
    model, processor = _load()
    inputs = processor(images=image, return_tensors="pt")
    inputs = {k: v.to(_device()) for k, v in inputs.items()}
    with torch.no_grad():
        feats = model.get_image_features(**inputs)
    return _l2_normalize(_pool(feats).cpu().numpy().astype(np.float32))[0]


def get_text_embedding(text: str) -> np.ndarray:
    """L2-normalized float32 embedding for a single text string (shape: (512,))."""
    model, processor = _load()
    inputs = processor(
        text=text, return_tensors="pt", padding=True, truncation=True
    )
    inputs = {k: v.to(_device()) for k, v in inputs.items()}
    with torch.no_grad():
        feats = model.get_text_features(**inputs)
    return _l2_normalize(_pool(feats).cpu().numpy().astype(np.float32))[0]


def get_image_embeddings_batch(images: List[Image.Image]) -> np.ndarray:
    """L2-normalized float32 embeddings for a list of PIL images (shape: (N, 512))."""
    model, processor = _load()
    inputs = processor(images=images, return_tensors="pt")
    inputs = {k: v.to(_device()) for k, v in inputs.items()}
    with torch.no_grad():
        feats = model.get_image_features(**inputs)
    return _l2_normalize(_pool(feats).cpu().numpy().astype(np.float32))


if __name__ == "__main__":
    from pathlib import Path

    from PIL import Image

    ROOT = Path(__file__).resolve().parents[1]
    sample = ROOT / "data" / "images" / "red_dress.jpg"

    img = Image.open(sample).convert("RGB")

    emb = get_image_embedding(img)
    print("image embedding :", emb.shape, emb.dtype, "| L2 norm:", round(float(np.linalg.norm(emb)), 6))

    text_emb = get_text_embedding("a red summer dress")
    print("text embedding  :", text_emb.shape, text_emb.dtype, "| L2 norm:", round(float(np.linalg.norm(text_emb)), 6))

    batch = [img, img]
    batch_embs = get_image_embeddings_batch(batch)
    print("batch embeddings:", batch_embs.shape, batch_embs.dtype)

    # cosine similarity via dot product (valid because vectors are L2-normalized)
    print("cos(img, text)  :", round(float(emb @ text_emb), 4))
