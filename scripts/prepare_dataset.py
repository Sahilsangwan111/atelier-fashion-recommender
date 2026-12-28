#!/usr/bin/env python3
"""Prepare a real-fashion catalog from raw datasets.

Supports:
- Kaggle Fashion-MNIST / Styles CSV (id, gender, masterCategory, subCategory, articleType, baseColour, season, year, usage, productDisplayName)
- Myntra-style CSVs with similar column sets.

Auto-detects column names (case-insensitive), maps to the canonical
output schema: id, filename, title, category, color, gender, price.

Usage:
    python scripts/prepare_dataset.py --limit 500
    python scripts/prepare_dataset.py --kaggle /path/to/styles.csv
    python scripts/prepare_dataset.py --myntra /path/to/dataset

The script writes:
  data/images/       — catalog images (JPG, validated)
  data/metadata.csv  — rows aligned to index later
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import sys
from pathlib import Path
from typing import List, Dict, Optional, Set

import PIL.Image

# ---------------------------------------------------------------------------
# Canonical output columns (must match what build_index.py / recommender.py expect)
# ---------------------------------------------------------------------------
OUT_COLUMNS = ["id", "filename", "title", "category", "color", "gender", "price"]

# ---------------------------------------------------------------------------
# Column aliases / mappings for known dataset shapes
# ---------------------------------------------------------------------------
KAGGLE_STYLE_ALIASES: Dict[str, str] = {
    # id
    "id": "id",
    # filename: numeric id -> {id}.jpg
    "filename": "filename",
    # title / product name
    "productdisplayname": "title",
    "product_display_name": "title",
    "productname": "title",
    "name": "title",
    # category: prefer masterCategory, fallback to articleType/subCategory combo
    "mastercategory": "category",
    "master_category": "category",
    "category": "category",
    # color / base colour
    "basecolour": "color",
    "base_colour": "color",
    "colour": "color",
    "color": "color",
    "basecolor": "color",
    "base_color": "color",
    # gender
    "gender": "gender",
}

MYNTRA_ALIASES: Dict[str, str] = {
    # typical myntra column names could go here
}


def _normalize(col: str) -> str:
    """Lower-case, strip, replace spaces/underscores with underscore."""
    if col is None:
        return ""
    return str(col).strip().lower().replace(" ", "_").replace("-", "_")


def _alias(name: str, aliases: Dict[str, str]) -> Optional[str]:
    """Return canonical key if *name* matches an alias, else None."""
    norm = _normalize(name)
    # exact match on normalized form
    if norm in aliases:
        return aliases[norm]
    # fuzzy: check if any alias normalizes to the same thing
    for k, v in aliases.items():
        if _normalize(k) == norm:
            return v
    return None


def _derive_category(row: Dict[str, str], aliases: Dict[str, str]) -> str:
    """Pick a readable category from available columns."""
    # Try explicit category column
    for key in ("category", "mastercategory", "master_category"):
        if key in row and row[key]:
            return str(row[key]).strip()
    # Build from articleType + subCategory
    at = row.get("articletype", "") or ""
    sc = row.get("subcategory", "") or ""
    if at or sc:
        return f"{at} {sc}".strip()
    return "Uncategorized"


def _derive_price(row: Dict[str, str]) -> str:
    """Return price string; dataset may not have it — default to 0.00."""
    # Some datasets include price; if not, return 0.00
    for key in ("price", "rp", "mrp", "saleprice"):
        if key in row and row[key]:
            try:
                v = float(row[key])
                return f"{v:.2f}"
            except ValueError:
                pass
    return "0.00"


def _valid_image(path: Path) -> bool:
    """Return True if Pillow can open and load the image."""
    try:
        with PIL.Image.open(path) as im:
            im.load()  # force load to catch corrupt data
        return True
    except Exception:
        return False


def detect_csv_type(path: Path) -> str:
    """Heuristically guess the dataset type from the header row."""
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        header = f.readline().strip()
    lower = header.lower()
    if "mastercategory" in lower and "basecolour" in lower and "productdisplayname" in lower:
        return "kaggle_style"
    if "mastercategory" in lower:
        return "kaggle_style"
    if "gender" in lower and "mastercategory" in lower:
        return "kaggle_style"
    # Default
    return "kaggle_style"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Prepare a real-fashion catalog from raw datasets."
    )
    parser.add_argument(
        "--limit", type=int, default=None,
        help="Max rows to process (safe on Windows CPU)."
    )
    parser.add_argument(
        "--kaggle", type=str, default="",
        help="Path to Kaggle styles.csv (auto-detected if omitted)."
    )
    parser.add_argument(
        "--myntra", type=str, default="",
        help="Path to Myntra dataset root folder."
    )
    args = parser.parse_args(argv)

    # ---- Resolve CSV path ----
    csv_path: Optional[Path] = None
    if args.kaggle:
        csv_path = Path(args.kaggle)
    elif args.myntra:
        csv_path = Path(args.myntra) / "styles.csv"
    else:
        # Auto-detect: look in cwd/raw_fashion then parent
        candidates = [
            Path("raw_fashion/styles.csv"),
            Path.cwd() / "raw_fashion" / "styles.csv",
            Path("/content/input/styles.csv"),
        ]
        for c in candidates:
            if c.is_file():
                csv_path = c
                break
        if csv_path is None:
            print("ERROR: Could not find styles.csv. Pass --kaggle /path/to/styles.csv", file=sys.stderr)
            return 1

    csv_path = Path(csv_path)
    ds_type = detect_csv_type(csv_path)
    aliases = KAGGLE_STYLE_ALIASES  # Myntra mapping could be added later

    # ---- Read CSV ----
    rows: List[Dict[str, str]] = []
    with open(csv_path, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        header = [h.strip().lower().replace(" ", "_").replace("-", "_") for h in reader.fieldnames or []]
        # remap header to canonical names where possible
        rename_map = {}
        for h in reader.fieldnames or []:
            norm = _normalize(h)
            mapped = _alias(h, aliases)
            if mapped:
                rename_map[h] = mapped
        # apply renames
        if rename_map:
            reader = csv.DictReader(f, fieldnames=list(rename_map.keys()) + [h for h in reader.fieldnames if h not in rename_map])
            # actually re-read simpler: just map in-place below
        for row in reader:
            # rename keys
            mapped_row: Dict[str, str] = {}
            for k, v in row.items():
                mapped_key = _alias(k, aliases) or _normalize(k)
                mapped_row[mapped_key] = v if v is not None else ""
            rows.append(mapped_row)

    # ---- Resolve raw images source dir ----
    raw_images_dir: Optional[Path] = None
    if args.myntra:
        raw_images_dir = Path(args.myntra) / "images"
    else:
        for cand in [Path("raw_fashion/images"), Path.cwd() / "raw_fashion" / "images"]:
            if cand.is_dir():
                raw_images_dir = cand
                break

    # ---- Process rows into canonical output ----
    out_rows: List[Dict[str, str]] = []
    images_dir = Path("data/images")
    images_dir.mkdir(parents=True, exist_ok=True)

    for i, row in enumerate(rows):
        if args.limit is not None and i >= args.limit:
            break

        # id
        raw_id = row.get("id", "").strip()
        if not raw_id:
            continue
        try:
            item_id = int(raw_id)
        except ValueError:
            continue

        # filename: {id}.jpg
        filename = f"{item_id}.jpg"

        # Locate source image (prefer raw_fashion/images, fallback to data/images)
        src_img = None
        if raw_images_dir is not None:
            cand = raw_images_dir / filename
            if cand.is_file():
                src_img = cand
        if src_img is None:
            cand = images_dir / filename
            if cand.is_file():
                src_img = cand

        if src_img is None:
            print(f"[skip] id={item_id}: missing image (looked in {raw_images_dir} and {images_dir})")
            continue
        if not _valid_image(src_img):
            print(f"[skip] id={item_id}: corrupt image {src_img}")
            continue

        # Copy validated image into data/images/
        dst = images_dir / filename
        if not dst.exists():
            import shutil
            shutil.copy2(src_img, dst)

        # title
        title = (row.get("title") or "").strip()
        if not title:
            title = f"Item {item_id}"

        # category
        category = _derive_category(row, aliases)
        if not category:
            category = "Uncategorized"

        # color
        color = (row.get("color") or "").strip()
        if not color:
            color = (row.get("basecolour") or "").strip() or "Unknown"

        # gender
        gender = (row.get("gender") or "").strip()
        if not gender:
            gender = "Unspecified"

        # price
        price = _derive_price(row)

        out_rows.append({
            "id": item_id,
            "filename": filename,
            "title": title,
            "category": category,
            "color": color,
            "gender": gender,
            "price": price,
        })

    # ---- Write metadata.csv ----
    meta_path = Path("data/metadata.csv")
    meta_path.parent.mkdir(parents=True, exist_ok=True)

    with open(meta_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUT_COLUMNS)
        writer.writeheader()
        for r in out_rows:
            writer.writerow(r)

    print(f"Wrote {len(out_rows)} rows to {meta_path}")
    print(f"Images in {images_dir}: {sum(1 for _ in images_dir.glob('*.jpg'))} .jpg files")
    return 0


if __name__ == "__main__":
    sys.exit(main())