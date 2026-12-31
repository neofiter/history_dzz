#!/usr/bin/env python3
"""Validate and publish responsive Earth WebP assets into the Pages build."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

VERSION = "18.1.0"
WIDTHS = (512, 1024, 1600, 2000)
FRAMES = tuple(f"{hour:02d}{minute:02d}" for hour in range(24) for minute in (0, 30))
EXPECTED_FILES = len(WIDTHS) * len(FRAMES)

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSET_SOURCE = REPO_ROOT / "assets" / "earth-webp"
LOADER_SOURCE = REPO_ROOT / "game" / "assets" / "js" / "earth-half-hour-clock.js"
SCRIPT_TAG_RE = re.compile(
    r"<script\b(?=[^>]*\bsrc\s*=\s*[\"'][^\"']*earth-half-hour-clock\.js(?:\?[^\"']*)?[\"'])[^>]*>.*?</script\s*>",
    re.IGNORECASE | re.DOTALL,
)


def fail(message: str) -> None:
    raise SystemExit(f"Earth WebP build validation failed: {message}")


def validate_assets() -> dict:
    manifest_path = ASSET_SOURCE / "manifest.json"
    if not manifest_path.is_file():
        fail(f"missing {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"invalid manifest.json: {exc}")

    if manifest.get("schemaVersion") != 1:
        fail("unsupported manifest schema")
    if manifest.get("frames") != list(FRAMES):
        fail("manifest must contain all 48 half-hour frames in order")
    if manifest.get("widths") != list(WIDTHS):
        fail(f"manifest widths must be {list(WIDTHS)}")
    if manifest.get("fileCount") != EXPECTED_FILES:
        fail(f"manifest fileCount must be {EXPECTED_FILES}")

    entries = manifest.get("files")
    if not isinstance(entries, list) or len(entries) != EXPECTED_FILES:
        fail(f"manifest must describe exactly {EXPECTED_FILES} WebP files")

    seen: set[tuple[int, str]] = set()
    for item in entries:
        try:
            frame = str(item["frame"])
            width = int(item["width"])
            relative_path = str(item["path"])
            expected_bytes = int(item["bytes"])
            expected_sha = str(item["sha256"]).lower()
            dimensions = str(item["dimensions"])
            content_type = str(item["contentType"]).lower()
        except (KeyError, TypeError, ValueError) as exc:
            fail(f"malformed manifest entry: {exc}")

        key = (width, frame)
        canonical_path = f"assets/earth-webp/{width}/{frame}.webp"
        if width not in WIDTHS or frame not in FRAMES:
            fail(f"unexpected width/frame pair: {key}")
        if key in seen:
            fail(f"duplicate width/frame pair: {key}")
        if relative_path != canonical_path:
            fail(f"unexpected path for {key}: {relative_path}")
        if dimensions != f"{width}x{width}" or content_type != "image/webp":
            fail(f"invalid dimensions or MIME type for {relative_path}")

        file_path = REPO_ROOT / relative_path
        if not file_path.is_file():
            fail(f"missing {relative_path}")
        data = file_path.read_bytes()
        if len(data) != expected_bytes:
            fail(f"byte-size mismatch for {relative_path}")
        if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            fail(f"invalid WebP signature for {relative_path}")
        actual_sha = hashlib.sha256(data).hexdigest()
        if actual_sha != expected_sha:
            fail(f"SHA-256 mismatch for {relative_path}")

        seen.add(key)

    if len(seen) != EXPECTED_FILES:
        fail(f"only {len(seen)} unique width/frame pairs were validated")

    for width in WIDTHS:
        folder = ASSET_SOURCE / str(width)
        actual_names = {path.name for path in folder.glob("*.webp")} if folder.is_dir() else set()
        expected_names = {f"{frame}.webp" for frame in FRAMES}
        if actual_names != expected_names:
            fail(f"{width}px folder does not contain exactly the 48 expected frames")

    return manifest


def publish(site_root: Path) -> None:
    manifest = validate_assets()
    if not LOADER_SOURCE.is_file():
        fail(f"missing shared loader {LOADER_SOURCE}")
    loader_text = LOADER_SOURCE.read_text(encoding="utf-8")
    if "assets/earth-webp/" not in loader_text or ".webp" not in loader_text:
        fail("shared loader does not point to the local WebP asset set")
    if ".png" in loader_text.lower() or "raw.githubusercontent.com" in loader_text:
        fail("shared loader still contains a PNG or remote image source")

    published_assets = site_root / "assets" / "earth-webp"
    published_assets.parent.mkdir(parents=True, exist_ok=True)
    if published_assets.exists():
        shutil.rmtree(published_assets)
    shutil.copytree(ASSET_SOURCE, published_assets)

    script_targets = {
        "site": site_root / "cosmic" / "assets" / "js" / "earth-half-hour-clock.js",
        "game": site_root / "game" / "assets" / "js" / "earth-half-hour-clock.js",
    }
    for target in script_targets.values():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LOADER_SOURCE, target)

    for theme_path in (
        site_root / "cosmic" / "assets" / "css" / "site-global-theme.css",
        site_root / "game" / "assets" / "css" / "site-global-theme.css",
    ):
        if not theme_path.is_file() or "#earth-clock-overlay" not in theme_path.read_text(encoding="utf-8"):
            fail(f"missing Earth overlay layout rules in {theme_path.relative_to(site_root)}")

    month_pages = list((site_root / "cosmic").glob("month-*.html"))
    if len(month_pages) != 12:
        fail(f"expected all 12 month pages, found {len(month_pages)}")

    html_files: list[Path] = []
    root_index = site_root / "index.html"
    if root_index.is_file():
        html_files.append(root_index)
    for directory in (site_root / "cosmic", site_root / "collections", site_root / "game"):
        if directory.is_dir():
            html_files.extend(sorted(directory.rglob("*.html")))

    if len(html_files) < 20:
        fail(f"expected the full site and game HTML set; found only {len(html_files)} pages")

    changed_pages = 0
    for page in sorted(set(html_files)):
        try:
            html = page.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            fail(f"non-UTF-8 HTML in {page.relative_to(site_root)}: {exc}")

        relative_page = page.relative_to(site_root)
        if relative_page.parts[0] == "game":
            loader_path = Path("game/assets/js/earth-half-hour-clock.js")
        else:
            loader_path = Path("cosmic/assets/js/earth-half-hour-clock.js")
        relative_loader = Path(os.path.relpath(loader_path, start=relative_page.parent)).as_posix()
        script_tag = (
            f'<script defer src="{relative_loader}?v={VERSION}" '
            f'data-earth-clock="{VERSION}"></script>'
        )

        html, _ = SCRIPT_TAG_RE.subn("", html)
        html, inserted = re.subn(
            r"</head\s*>",
            lambda match: script_tag + "\n" + match.group(0),
            html,
            count=1,
            flags=re.IGNORECASE,
        )
        if inserted != 1:
            fail(f"could not insert the Earth loader into {relative_page}")

        tags = re.findall(
            r"<script\b(?=[^>]*\bsrc\s*=\s*[\"'][^\"']*earth-half-hour-clock\.js(?:\?[^\"']*)?[\"'])[^>]*>",
            html,
            flags=re.IGNORECASE,
        )
        if len(tags) != 1:
            fail(f"expected one Earth loader tag in {relative_page}; found {len(tags)}")
        if "site-v16.5-earth-half-hourly" in html or re.search(
            r"earth-half-hour-clock\.js[^\"']*\.png", html, re.IGNORECASE
        ):
            fail(f"legacy PNG Earth source still referenced in {relative_page}")

        page.write_text(html, encoding="utf-8", newline="")
        changed_pages += 1

    if not (published_assets / "manifest.json").is_file():
        fail("published manifest.json is missing")
    if script_targets["site"].read_bytes() != script_targets["game"].read_bytes():
        fail("site and game do not share the same loader source")

    total_bytes = int(manifest.get("totalBytes", 0))
    print(
        f"Responsive Earth WebP ready: {len(FRAMES)} frames × {len(WIDTHS)} sizes "
        f"= {EXPECTED_FILES} verified images ({total_bytes:,} bytes); "
        f"shared loader installed on {changed_pages} HTML pages. PNG fallback is disabled."
    )


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: inject-earth-webp.py <pages-build-directory>")
    site_root = Path(sys.argv[1]).resolve()
    if not site_root.is_dir():
        fail(f"build directory does not exist: {site_root}")
    publish(site_root)


if __name__ == "__main__":
    main()
