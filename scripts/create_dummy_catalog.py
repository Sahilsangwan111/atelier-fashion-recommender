"""Create a dummy fashion catalog for offline pipeline testing.

Generates 6-8 synthetic clothing images (solid-color Pillow renders) in
data/images/ and a matching data/metadata.csv with columns:
id, filename, title, category, color, gender, price.

Run:
    python scripts/create_dummy_catalog.py
"""

import csv
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMAGES_DIR = ROOT / "data" / "images"
METADATA_CSV = ROOT / "data" / "metadata.csv"

COLORS = {
    "red": (220, 50, 50),
    "blue": (50, 100, 220),
    "green": (60, 180, 90),
    "yellow": (240, 210, 60),
    "black": (30, 30, 30),
    "white": (245, 245, 245),
    "pink": (230, 130, 190),
    "navy": (20, 40, 90),
}

CATALOG = [
    # id, filename, title, category, color, gender, price
    (1, "red_dress.jpg", "Red Summer Dress", "dress", "red", "women", 59.99),
    (2, "blue_shirt.jpg", "Blue Oxford Shirt", "shirt", "blue", "men", 45.00),
    (3, "green_pants.jpg", "Green Chino Pants", "pants", "green", "men", 49.50),
    (4, "black_blazer.jpg", "Black Wool Blazer", "blazer", "black", "women", 120.00),
    (5, "white_tshirt.jpg", "White Cotton T-Shirt", "t-shirt", "white", "unisex", 19.99),
    (6, "pink_skirt.jpg", "Pink Pleated Skirt", "skirt", "pink", "women", 35.00),
    (7, "navy_short.jpg", "Navy Swim Shorts", "shorts", "navy", "men", 29.99),
    (8, "yellow_sweater.jpg", "Yellow Knit Sweater", "sweater", "yellow", "women", 65.00),
]

IMG_SIZE = (224, 224)


def make_image(color_rgb, path):
    """Render a solid-color swatch with a subtle gradient so items are visually distinct."""
    arr = np.zeros((IMG_SIZE[1], IMG_SIZE[0], 3), dtype=np.uint8)
    base = np.array(color_rgb, dtype=np.uint8)
    # slight vertical gradient so it isn't perfectly flat (helps embeddings differ)
    for y in range(IMG_SIZE[1]):
        factor = 0.85 + 0.30 * (y / IMG_SIZE[1])
        arr[y, :] = np.clip(base * factor, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(path, quality=90)


def main():
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for item_id, filename, title, category, color, gender, price in CATALOG:
        img_path = IMAGES_DIR / filename
        make_image(COLORS[color], img_path)
        rows.append({
            "id": item_id,
            "filename": filename,
            "title": title,
            "category": category,
            "color": color,
            "gender": gender,
            "price": f"{price:.2f}",
        })

    with open(METADATA_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["id", "filename", "title", "category", "color", "gender", "price"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Created {len(rows)} images in {IMAGES_DIR}")
    print(f"Wrote metadata to {METADATA_CSV}")


if __name__ == "__main__":
    main()
