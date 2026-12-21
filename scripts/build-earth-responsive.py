#!/usr/bin/env python3
"""Build responsive WebP variants from the two-volume Earth frame ZIP."""
# Faster balanced WebP encoding; this derivative is generated only on the staging branch.
from pathlib import Path
from PIL import Image
import hashlib
import io
import re
import sys
import zipfile

SIZES = (512, 1024, 1600)
EXPECTED = {f"{h:02d}{m:02d}.png" for h in range(24) for m in (0, 30)}

def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: build-earth-responsive.py FIRST_VOLUME LAST_VOLUME OUTPUT_ZIP")
    first_path, last_path, output_path = map(Path, sys.argv[1:])
    first_size = first_path.stat().st_size
    joined_path = output_path.with_suffix(".joined.zip")
    with joined_path.open("wb") as out:
        for path in (first_path, last_path):
            with path.open("rb") as src:
                while True:
                    chunk = src.read(4 * 1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)

    source = zipfile.ZipFile(joined_path, "r")
    infos = source.infolist()
    names = {info.filename for info in infos}
    if names != EXPECTED or len(infos) != 48:
        raise SystemExit(f"Unexpected Earth frame inventory: {len(infos)} entries; missing={sorted(EXPECTED-names)[:5]}; extra={sorted(names-EXPECTED)[:5]}")

    for info in infos:
        if getattr(info, "volume", 0) == 0:
            info.header_offset -= first_size
    ordered = sorted(infos, key=lambda item: item.header_offset)
    for left, right in zip(ordered, ordered[1:]):
        left._end_offset = right.header_offset
    ordered[-1]._end_offset = source.start_dir

    out_zip = zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_STORED)
    source_hashes = []
    try:
        for info in infos:
            raw = source.read(info)
            source_hashes.append((info.filename, hashlib.sha256(raw).hexdigest()))
            with Image.open(io.BytesIO(raw)) as im:
                if im.format != "PNG" or im.size != (2000, 2000):
                    raise SystemExit(f"Unexpected source image: {info.filename} {im.format} {im.size}")
                rgba = im.convert("RGBA")
                frame = info.filename[:-4]
                for width in SIZES:
                    resized = rgba.resize((width, width), Image.Resampling.LANCZOS)
                    buffer = io.BytesIO()
                    resized.save(buffer, format="WEBP", quality=82, method=4)
                    out_zip.writestr(f"{width}/{frame}.webp", buffer.getvalue())
        out_zip.close()
    finally:
        source.close()
        if out_zip.fp:
            out_zip.close()
        joined_path.unlink(missing_ok=True)

    check = zipfile.ZipFile(output_path, "r")
    entries = check.namelist()
    expected_entries = {f"{width}/{frame[:-4]}.webp" for frame in EXPECTED for width in SIZES}
    if len(entries) != 144 or set(entries) != expected_entries or check.testzip() is not None:
        raise SystemExit("Responsive WebP archive validation failed")
    check.close()

    digest = hashlib.sha256(output_path.read_bytes()).hexdigest()
    print(f"frames=48 variants=144 sizes={SIZES} bytes={output_path.stat().st_size} sha256={digest}")

if __name__ == "__main__":
    main()
