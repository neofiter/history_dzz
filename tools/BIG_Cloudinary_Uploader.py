#!/usr/bin/env python3
"""Upload each BIG_min JPEG separately to Cloudinary and save an ID->URL map.

No ZIP is uploaded. Credentials are requested interactively and are not saved.
"""
from __future__ import annotations

import argparse
import getpass
import csv
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict

FILENAME_RE = re.compile(r"^BIG_(?P<sequence>\d{4})_(?P<date>\d{8})_(?P<image_id>\d{10})\.jpg$", re.I)
FIELDS = [
    "filename", "event_date", "image_id", "public_id", "secure_url",
    "width", "height", "bytes", "status", "error",
]


def load_sdk():
    try:
        import cloudinary
        import cloudinary.uploader
        from cloudinary.exceptions import Error as CloudinaryError
    except ImportError as exc:
        raise SystemExit("Cloudinary SDK is missing.") from exc

    cloudinary_url = os.environ.get("CLOUDINARY_URL", "").strip()
    if not cloudinary_url.startswith("cloudinary://"):
        print("Введите Cloudinary API credentials. Значение не будет записано в файл.")
        api_key = input("API key: ").strip()
        api_secret = getpass.getpass("API secret (ввод скрыт): ").strip()
        cloud_name = input("Cloud name [zcx361k6]: ").strip() or "zcx361k6"
        if not api_key or not api_secret or not cloud_name:
            raise SystemExit("Не заполнены обязательные данные Cloudinary.")
        cloudinary.config(cloud_name=cloud_name, api_key=api_key, api_secret=api_secret, secure=True)
        return cloudinary, cloudinary.uploader, CloudinaryError
    cloudinary.config(secure=True)
    return cloudinary, cloudinary.uploader, CloudinaryError


def read_done(csv_path: Path) -> set[str]:
    done: set[str] = set()
    if not csv_path.exists():
        return done
    try:
        with csv_path.open("r", newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if row.get("status") in ("uploaded", "already_exists") and row.get("image_id"):
                    done.add(row["image_id"])
    except (OSError, csv.Error):
        pass
    return done


def write_row(csv_path: Path, row: Dict[str, object]) -> None:
    new_file = not csv_path.exists() or csv_path.stat().st_size == 0
    with csv_path.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in FIELDS})
        f.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload each BIG thumbnail individually to Cloudinary.")
    parser.add_argument("--input-dir", default="min", help="Folder containing BIG_*.jpg files (default: ./min)")
    parser.add_argument("--folder", default="history_dzz/min", help="Cloudinary folder (default: history_dzz/min)")
    parser.add_argument("--output", default="BIG_min_cloudinary_map.csv", help="CSV output path")
    parser.add_argument("--limit", type=int, default=0, help="Optional maximum number of files for a test run")
    parser.add_argument("--pause", type=float, default=0.15, help="Pause between uploads in seconds")
    parser.add_argument("--retry", type=int, default=3, help="Retries for transient failures")
    parser.add_argument("--force", action="store_true", help="Re-upload and overwrite same public IDs (not recommended)")
    args = parser.parse_args()

    _, uploader, CloudinaryError = load_sdk()
    input_dir = Path(args.input_dir).expanduser().resolve()
    output_csv = Path(args.output).expanduser().resolve()
    if not input_dir.is_dir():
        raise SystemExit(f"Input folder not found: {input_dir}")

    files = sorted(input_dir.glob("BIG_*.jpg"))
    parsed = []
    for path in files:
        match = FILENAME_RE.match(path.name)
        if match:
            parsed.append((path, match.group("date"), match.group("image_id")))
    if not parsed:
        raise SystemExit(f"No filenames matching BIG_NNNN_YYYYMMDD_##########.jpg found in {input_dir}")

    done = set() if args.force else read_done(output_csv)
    pending = [item for item in parsed if args.force or item[2] not in done]
    if args.limit > 0:
        pending = pending[:args.limit]

    print(f"Found: {len(parsed)} valid JPEGs; already uploaded in map: {len(done)}; pending: {len(pending)}")
    print(f"Cloudinary folder: {args.folder}")
    ok = 0
    failed = 0
    skipped_size = 0

    for index, (path, date, image_id) in enumerate(pending, start=1):
        size = path.stat().st_size
        if size > 10 * 1024 * 1024:
            skipped_size += 1
            write_row(output_csv, {
                "filename": path.name, "event_date": date, "image_id": image_id,
                "public_id": f"{args.folder}/{image_id}", "bytes": size,
                "status": "skipped_size", "error": "Exceeds Cloudinary 10 MB image limit",
            })
            continue

        result = None
        error_text = ""
        for attempt in range(args.retry + 1):
            try:
                result = uploader.upload(
                    str(path), resource_type="image", type="upload", folder=args.folder,
                    public_id=image_id, use_filename=False, unique_filename=False,
                    overwrite=bool(args.force), backup=False,
                    tags=["history_dzz", "big", "min", "2026"],
                    context=f"source_filename={path.name}|event_date={date}|image_id={image_id}",
                )
                break
            except CloudinaryError as exc:
                error_text = str(exc)
                if attempt < args.retry:
                    time.sleep(min(2 ** attempt, 8))
            except Exception as exc:  # noqa: BLE001
                error_text = f"{type(exc).__name__}: {exc}"
                if attempt < args.retry:
                    time.sleep(min(2 ** attempt, 8))

        if result:
            ok += 1
            write_row(output_csv, {
                "filename": path.name, "event_date": date, "image_id": image_id,
                "public_id": result.get("public_id", f"{args.folder}/{image_id}"),
                "secure_url": result.get("secure_url", ""),
                "width": result.get("width", ""), "height": result.get("height", ""),
                "bytes": result.get("bytes", size), "status": "uploaded", "error": "",
            })
            print(f"[{index}/{len(pending)}] uploaded {image_id}")
        else:
            failed += 1
            write_row(output_csv, {
                "filename": path.name, "event_date": date, "image_id": image_id,
                "public_id": f"{args.folder}/{image_id}", "bytes": size,
                "status": "failed", "error": error_text,
            })
            print(f"[{index}/{len(pending)}] FAILED {image_id}: {error_text}", file=sys.stderr)
        if args.pause > 0:
            time.sleep(args.pause)

    print("\nFinished")
    print(f"Uploaded: {ok}; failed: {failed}; too large: {skipped_size}")
    print(f"URL map: {output_csv}")
    return 0 if failed == 0 and skipped_size == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
