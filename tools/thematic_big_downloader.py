# -*- coding: utf-8 -*-
"""Resumable downloader for BIG image URLs stored in the thematic HTML catalogs. Version 1.1.0."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Callable

try:
    from PIL import Image
except Exception:
    Image = None

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
REPORT_FIELDS = [
    "big_download_status", "big_local_path", "big_bytes", "big_sha256",
    "big_http_status", "big_downloaded_at", "big_error"
]


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_valid_jpeg(path: Path) -> tuple[bool, int, int]:
    if not path.is_file() or path.stat().st_size < 4:
        return False, 0, 0
    if Image is None:
        with path.open("rb") as f:
            head = f.read(3)
            f.seek(-2, os.SEEK_END)
            tail = f.read(2)
        return head == b"\xff\xd8\xff" and tail == b"\xff\xd9", 0, 0
    try:
        with Image.open(path) as im:
            if im.format != "JPEG":
                return False, 0, 0
            width, height = im.size
            im.verify()
        return True, int(width), int(height)
    except Exception:
        return False, 0, 0


def _safe_slug(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_-]+", "_", value or "collection").strip("_")
    return value or "collection"


def _read_catalog(path: Path) -> tuple[list[dict], list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(8192)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
        except csv.Error:
            dialect = csv.excel
            dialect.delimiter = ";"
        reader = csv.DictReader(f, dialect=dialect)
        headers = [(h or "").lstrip("\ufeff").strip() for h in (reader.fieldnames or [])]
        rows = []
        for raw in reader:
            row = {}
            for key, value in raw.items():
                clean_key = (key or "").lstrip("\ufeff").strip()
                if clean_key:
                    row[clean_key] = value or ""
            rows.append(row)
    if "big_source_url" not in headers:
        raise RuntimeError(f"В каталоге {path.name} нет столбца big_source_url.")
    if "source_order" not in headers or "image_id" not in headers:
        raise RuntimeError(f"В каталоге {path.name} отсутствуют source_order или image_id.")
    return rows, headers


def _write_report(path: Path, rows: list[dict], headers: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(headers)
    for name in REPORT_FIELDS:
        if name not in fieldnames:
            fieldnames.append(name)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, path)


def _download_one(row: dict, collection: str, big_root: Path, retries: int,
                  timeout: int, state: dict, state_lock: threading.Lock,
                  log_cb: Callable[[str], None]) -> dict:
    url = (row.get("big_source_url") or "").strip()
    order = row.get("source_order", "").strip()
    image_id = row.get("image_id", "").strip()
    if not url or not url.lower().startswith(("http://", "https://")):
        return {"big_download_status": "ERROR", "big_error": "Нет корректного BIG URL"}
    if not image_id:
        return {"big_download_status": "ERROR", "big_error": "Не указан image_id"}

    try:
        order_num = int(float(order))
    except Exception:
        order_num = 0
    filename = f"BIG_{order_num:04d}_00000000_{image_id}.jpg"
    folder = big_root / _safe_slug(collection)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    relative = str(target.relative_to(big_root.parent)).replace("\\", "/")

    # Completed files are accepted only after image validation and local hashing.
    if target.exists():
        valid, width, height = _is_valid_jpeg(target)
        if valid:
            digest = _sha256(target)
            with state_lock:
                state_key = f"{collection}/{order}/{image_id}"
                state[state_key] = {
                    "status": "SKIPPED_EXISTING_VALID_JPEG", "path": relative,
                    "bytes": target.stat().st_size, "sha256": digest,
                    "verified_at": _now(), "width": width, "height": height
                }
            return {
                "big_download_status": "SKIPPED_EXISTING_VALID_JPEG",
                "big_local_path": relative, "big_bytes": target.stat().st_size,
                "big_sha256": digest, "big_http_status": "",
                "big_downloaded_at": "", "big_error": ""
            }
        return {
            "big_download_status": "CONFLICT_NOT_OVERWRITTEN",
            "big_local_path": relative, "big_bytes": target.stat().st_size,
            "big_sha256": _sha256(target), "big_http_status": "",
            "big_downloaded_at": "", "big_error": "Файл с таким целевым именем уже существует, но не является корректным JPEG; перезапись запрещена"
        }

    # Never overwrite an earlier interrupted .part file; each attempt gets a unique temp path.
    temp = target.with_name(target.name + f".{threading.get_ident()}.{int(time.time() * 1000)}.part")
    last_error = ""
    last_status = ""
    for attempt in range(1, retries + 1):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                    "Referer": "https://www.roscosmos.ru/"
                }
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                last_status = str(getattr(response, "status", 200))
                if not 200 <= int(last_status) < 300:
                    raise RuntimeError(f"HTTP {last_status}")
                content_type = (response.headers.get("Content-Type") or "").lower()
                total = 0
                with temp.open("xb") as out:
                    while True:
                        block = response.read(1024 * 1024)
                        if not block:
                            break
                        out.write(block)
                        total += len(block)
                if total < 4:
                    raise RuntimeError("Ответ сервера пустой или слишком короткий")
                valid, width, height = _is_valid_jpeg(temp)
                if not valid:
                    raise RuntimeError(f"Ответ не прошёл проверку JPEG (Content-Type: {content_type or 'unknown'})")
                digest = _sha256(temp)
                # Atomic promotion; never replace a file created by another process.
                try:
                    os.link(temp, target)
                    temp.unlink()
                except FileExistsError:
                    temp.unlink(missing_ok=True)
                    raise RuntimeError("Целевой файл появился во время загрузки; перезапись запрещена")
                except OSError:
                    if target.exists():
                        temp.unlink(missing_ok=True)
                        raise RuntimeError("Целевой файл появился во время загрузки; перезапись запрещена")
                    os.rename(temp, target)
                with state_lock:
                    state_key = f"{collection}/{order}/{image_id}"
                    state[state_key] = {
                        "status": "DOWNLOADED", "url": url, "path": relative,
                        "bytes": target.stat().st_size, "sha256": digest,
                        "downloaded_at": _now(), "http_status": last_status,
                        "width": width, "height": height
                    }
                log_cb(f"BIG загружен: {relative} ({width}×{height}, {total} bytes)")
                return {
                    "big_download_status": "DOWNLOADED", "big_local_path": relative,
                    "big_bytes": total, "big_sha256": digest,
                    "big_http_status": last_status, "big_downloaded_at": _now(),
                    "big_error": ""
                }
        except urllib.error.HTTPError as exc:
            last_status = str(exc.code)
            last_error = f"HTTP {exc.code}: {exc.reason}"
            if exc.code not in (408, 425, 429, 500, 502, 503, 504):
                break
        except Exception as exc:
            last_error = str(exc)
            if temp.exists():
                temp.unlink(missing_ok=True)
        if attempt < retries:
            time.sleep(min(2 ** (attempt - 1), 8))

    if temp.exists():
        temp.unlink(missing_ok=True)
    log_cb(f"BIG не загружен: {collection}/{order}/{image_id}: {last_error}")
    return {
        "big_download_status": "ERROR", "big_local_path": relative,
        "big_bytes": 0, "big_sha256": "", "big_http_status": last_status,
        "big_downloaded_at": "", "big_error": last_error
    }


def download_catalogs(catalog_paths: list[Path], output_root: Path,
                      progress_cb: Callable[[int, int], None] | None = None,
                      log_cb: Callable[[str], None] | None = None,
                      workers: int = 4, retries: int = 3, timeout: int = 60) -> dict:
    """Download each catalog BIG URL, preserving originals and writing resumable reports."""
    progress_cb = progress_cb or (lambda current, total: None)
    log_cb = log_cb or (lambda message: None)
    output_root = Path(output_root)
    big_root = output_root / "BIG"
    big_root.mkdir(parents=True, exist_ok=True)
    state_path = output_root / ".big_download_state.json"
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Файл состояния загрузчика повреждён: {state_path}: {exc}")
    else:
        state = {}
    state_lock = threading.Lock()
    jobs = []
    reports = []
    for catalog_path in catalog_paths:
        catalog_path = Path(catalog_path)
        rows, headers = _read_catalog(catalog_path)
        if not rows:
            log_cb(f"Каталог пустой: {catalog_path.name}")
            continue
        collection_slug = _safe_slug(rows[0].get("collection_id") or catalog_path.stem)
        for row in rows:
            jobs.append((catalog_path, collection_slug, row))
        reports.append((catalog_path, rows, headers, collection_slug))

    total = len(jobs)
    if total == 0:
        raise RuntimeError("В выбранных CSV-каталогах нет строк для загрузки.")
    log_cb(f"Загрузка BIG: {total} строк, потоков: {max(1, min(int(workers), 8))}, повторов: {retries}")
    future_map = {}
    results = []
    completed = 0
    with ThreadPoolExecutor(max_workers=max(1, min(int(workers), 8))) as pool:
        for catalog_path, collection, row in jobs:
            future = pool.submit(
                _download_one, row, collection, big_root, retries, timeout,
                state, state_lock, log_cb
            )
            future_map[future] = (catalog_path, row)
        for future in as_completed(future_map):
            catalog_path, row = future_map[future]
            try:
                status = future.result()
            except Exception as exc:
                status = {"big_download_status": "ERROR", "big_error": str(exc)}
            row.update(status)
            results.append(status)
            completed += 1
            progress_cb(completed, total)
            # Save progress after each finished item: a restart will skip validated local JPEGs.
            with state_lock:
                state_temp = state_path.with_name(state_path.name + ".tmp")
                state_temp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
                os.replace(state_temp, state_path)
            report = next(x for x in reports if x[0] == catalog_path)
            report_path = output_root / f"{catalog_path.stem}_BIG_download_report.csv"
            _write_report(report_path, report[1], report[2])

    summary = {}
    for status in results:
        key = status.get("big_download_status", "ERROR")
        summary[key] = summary.get(key, 0) + 1
    manifest_path = output_root / "BIG_download_manifest.csv"
    manifest_rows = []
    for catalog_path, rows, headers, collection in reports:
        for row in rows:
            rec = {k: row.get(k, "") for k in headers}
            rec["catalog_source"] = catalog_path.name
            for key in REPORT_FIELDS:
                rec[key] = row.get(key, "")
            manifest_rows.append(rec)
    fields = list(dict.fromkeys(headers + ["catalog_source"] + REPORT_FIELDS))
    _write_report(manifest_path, manifest_rows, fields)
    log_cb(f"Итог загрузки BIG: {summary}; манифест: {manifest_path}")
    return {"total": total, "summary": summary, "manifest": manifest_path, "big_folder": big_root}


def main() -> int:
    # Windows Actions and legacy consoles may default to cp1252; keep Russian logs printable.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    parser = argparse.ArgumentParser(description="Скачать BIG изображения по URL из HTML-каталогов")
    parser.add_argument("catalogs", nargs="+", help="CSV каталоги MIN/BIG")
    parser.add_argument("--output", default="downloads", help="Папка результата")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    paths = [Path(p) for p in args.catalogs]
    result = download_catalogs(
        paths, Path(args.output),
        progress_cb=lambda i, n: print(f"[{i}/{n}]"),
        log_cb=print, workers=args.workers, retries=args.retries, timeout=args.timeout
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    return 1 if result["summary"].get("ERROR", 0) or result["summary"].get("CONFLICT_NOT_OVERWRITTEN", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
