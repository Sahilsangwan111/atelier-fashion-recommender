"""BLIP image captioning.

Loads ``Salesforce/blip-image-captioning-base`` once as a module singleton
and auto-detects CUDA vs CPU (CPU-friendly on torch 2.7.0+cpu).
"""

from __future__ import annotations

import torch
from PIL import Image
from transformers import BlipForConditionalGeneration, BlipProcessor

MODEL_NAME = "Salesforce/blip-image-captioning-base"

_DEVICE = None
_MODEL = None
_PROCESSOR = None


def _device() -> torch.device:
    global _DEVICE
    if _DEVICE is None:
        _DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return _DEVICE


def _load():
    """Lazy-load the BLIP model + processor (singleton)."""
    global _MODEL, _PROCESSOR
    if _MODEL is None:
        _PROCESSOR = BlipProcessor.from_pretrained(MODEL_NAME)
        _MODEL = BlipForConditionalGeneration.from_pretrained(MODEL_NAME).to(_device()).eval()
    return _MODEL, _PROCESSOR


def generate_caption(image: Image.Image) -> str:
    """Generate a caption string for a single PIL image."""
    model, processor = _load()
    inputs = processor(images=image, return_tensors="pt")
    inputs = {k: v.to(_device()) for k, v in inputs.items()}
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=50)
    return processor.decode(out[0], skip_special_tokens=True).strip()


if __name__ == "__main__":
    from pathlib import Path

    from PIL import Image

    ROOT = Path(__file__).resolve().parents[1]
    sample = ROOT / "data" / "images" / "red_dress.jpg"

    img = Image.open(sample).convert("RGB")
    caption = generate_caption(img)
    print("caption:", caption)
