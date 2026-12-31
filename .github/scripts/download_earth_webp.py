#!/usr/bin/env python3
"""Import all 48 half-hour Earth frames in four WebP sizes from the existing public loader."""
from __future__ import annotations

import concurrent.futures
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://history-dzz-independent-loader.neofiter.workers.dev/earth"
WIDTHS = (512, 1024, 1600, 2000)
FRAMES = [f"{hour:02d}{minute:02d}" for hour in range(24) for minute in (0, 30)]
ROOT = Path("assets/earth-webp")
MAX_WORKERS = 8
RETRIES = 4

def source_url(frame: str, width: int) -> str:
    if width == 2000:
        return f"{BASE}/full-webp/{frame}.webp"
    return f"{BASE}/variant/{frame}/{width}.webp"

def fetch_one(frame: str, width: int) -> dict:
    url = source_url(frame, width)
    target = ROOT / str(width) / f"{frame}.webp"
    target.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None

    for attempt in range(RETRIES):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "history-dzz-earth-assets-import/1.0", "Accept": "image/webp"},
            )
            with urllib.request.urlopen(request, timeout=90) as response:
                status = response.status
                content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                data = response.read()

            if status != 200:
                raise RuntimeError(f"HTTP {status}: {url}")
            if content_type != "image/webp":
                raise RuntimeError(f"Unexpected Content-Type {content_type!r}: {url}")
            if len(data) < 16 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
                raise RuntimeError(f"Invalid WebP signature: {url}")

            from PIL import Image
            with Image.open(io.BytesIO(data)) as image:
                if image.format != "WEBP":
                    raise RuntimeError(f"Decoded format is {image.format!r}: {url}")
                actual_size = image.size
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                actual_size = image.size

            if actual_size != (width, width):
                raise RuntimeError(f"Expected {width}x{width}, got {actual_size}: {url}")

            temp = target.with_suffix(".webp.tmp")
            temp.write_bytes(data)
            os.replace(temp, target)

            return {
                "frame": frame,
                "width": width,
                "path": target.as_posix(),
                "source": url,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "dimensions": f"{width}x{width}",
                "contentType": content_type,
            }
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, RuntimeError, OSError) as exc:
            last_error = exc
            if attempt + 1 < RETRIES:
                time.sleep(2 ** attempt)

    raise RuntimeError(f"Could not download {url}: {last_error}")

def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    tasks = [(frame, width) for width in WIDTHS for frame in FRAMES]
    results: list[dict] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(fetch_one, frame, width): (frame, width) for frame, width in tasks}
        for index, future in enumerate(concurrent.futures.as_completed(futures), start=1):
            item = future.result()
            results.append(item)
            if index % 16 == 0 or index == len(tasks):
                print(f"Downloaded and verified {index}/{len(tasks)} WebP files", flush=True)

    results.sort(key=lambda item: (item["width"], item["frame"]))
    expected = {(frame, width) for width in WIDTHS for frame in FRAMES}
    actual = {(item["frame"], item["width"]) for item in results}
    if actual != expected or len(results) != 192:
        missing = sorted(expected - actual)
        raise SystemExit(f"Asset inventory mismatch: got {len(results)} files, missing={missing[:10]}")

    sums = "".join(f'{item["sha256"]}  {item["path"]}\n' for item in results)
    (ROOT / "SHA256SUMS").write_text(sums, encoding="utf-8")

    by_width = {
        str(width): {
            "count": sum(1 for item in results if item["width"] == width),
            "bytes": sum(item["bytes"] for item in results if item["width"] == width),
        }
        for width in WIDTHS
    }
    manifest = {
        "schemaVersion": 1,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "description": "Half-hour Earth WebP frames for future local GitHub integration; no runtime Cloudflare dependency.",
        "sourceBase": BASE,
        "frames": FRAMES,
        "widths": list(WIDTHS),
        "fileCount": len(results),
        "totalBytes": sum(item["bytes"] for item in results),
        "byWidth": by_width,
        "files": results,
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    readme = """# Earth WebP assets

Offline copy of the complete half-hour Earth image set for future integration into the site.

- 48 frames: every hour at :00 and :30.
- Four square WebP sizes per frame: 512, 1024, 1600 and 2000 pixels.
- 192 images total.
- Files are grouped by width: WIDTH/HHMM.webp.
- manifest.json records source URL, dimensions, file size and SHA-256 for each image.
- SHA256SUMS provides a separate checksum list.

The 2000 px set is the original full-resolution WebP from the source bucket. The 512/1024/1600 px variants are downloaded from the responsive image endpoints. The copy in this repository is static; the live site is not configured to load these files.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")

    print(f"Verified {len(results)} WebP files; total {sum(item['bytes'] for item in results):,} bytes.", flush=True)
    print(json.dumps(by_width, indent=2), flush=True)

if __name__ == "__main__":
    main()
