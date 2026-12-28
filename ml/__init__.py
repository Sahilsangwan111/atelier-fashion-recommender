"""Fashion recommendation ML package.

Public surface:
    from ml.embedder import get_image_embedding, get_text_embedding, get_image_embeddings_batch
    from ml.captioner import generate_caption

Models (Fashion-CLIP + BLIP) are loaded once as module singletons and
auto-detect CUDA vs CPU.
"""

from .embedder import (
    get_image_embedding,
    get_image_embeddings_batch,
    get_text_embedding,
)
from .captioner import generate_caption

__all__ = [
    "get_image_embedding",
    "get_text_embedding",
    "get_image_embeddings_batch",
    "generate_caption",
]
