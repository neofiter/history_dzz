#!/usr/bin/env python3
"""Build a deterministic image-ID to exact GitHub path index for v16 QA."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[1]
rx = re.compile(r"^min_\d{4}_\d{8}_\d{10}\.jpg$")
items = {}
for p in sorted((root / "assets" / "min").glob("min_*.jpg")):
    m = rx.match(p.name)
    if not m:
        continue
    image_id = p.stem.rsplit("_", 1)[-1]
    if image_id in items:
        raise SystemExit(f"duplicate image ID {image_id}: {items[image_id]} and {p}")
    items[image_id] = p.relative_to(root).as_posix()
out = root / "v16-image-path-index.json"
out.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"indexed {len(items)} unique image IDs")
if len(items) != 885:
    raise SystemExit(f"expected 885 min assets, found {len(items)}")
