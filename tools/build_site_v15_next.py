#!/usr/bin/env python3
# v16 follow-up: retain the reproducible v15 source export for the review/fix iteration.
"""Build an isolated v15 test archive from the v14 source without replacing v14."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site-source-v14-full.tar.xz"
OUTPUT = ROOT / "site-source-v15-next-full.tar.xz"
REPORT = ROOT / "SITE_V15_NEXT_BUILD_REPORT.json"
VIEWER_DIR = ROOT / "site-v15"
VARIANTS = ("cosmic", "orbital", "roscosmos")
MONTHS = tuple(f"month-{month:02d}.html" for month in range(1, 13))
CSS_MARKER = 'data-site-v15-viewer-css'
JS_MARKER = 'data-site-v15-viewer-js'


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_extract(archive_path: Path, destination: Path) -> int:
    count = 0
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:xz") as archive:
        for member in archive.getmembers():
            name = member.name.removeprefix("./")
            posix = PurePosixPath(name)
            if posix.is_absolute() or ".." in posix.parts:
                raise RuntimeError(f"Unsafe archive member: {member.name}")
            target = destination.joinpath(*posix.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                raise RuntimeError(f"Unsupported archive member type: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise RuntimeError(f"Cannot read archive member: {member.name}")
            target.write_bytes(source.read())
            try:
                target.chmod(member.mode & 0o777)
            except OSError:
                pass
            count += 1
    return count


def inject_assets(page: Path, css_relative: str, js_relative: str) -> None:
    html = page.read_text(encoding="utf-8")
    if "image-original" not in html:
        raise RuntimeError(f"Photo viewer hook not found in {page}")
    if CSS_MARKER not in html:
        css_tag = f'<link rel="stylesheet" href="{css_relative}" {CSS_MARKER}>\n'
        if "</head>" not in html:
            raise RuntimeError(f"No closing head tag in {page}")
        html = html.replace("</head>", css_tag + "</head>", 1)
    if JS_MARKER not in html:
        js_tag = f'<script src="{js_relative}" {JS_MARKER}></script>\n'
        if "</body>" not in html:
            raise RuntimeError(f"No closing body tag in {page}")
        html = html.replace("</body>", js_tag + "</body>", 1)
    page.write_text(html, encoding="utf-8")


def pack_site(source_dir: Path, archive_path: Path) -> int:
    entries = sorted(source_dir.rglob("*"), key=lambda item: item.relative_to(source_dir).as_posix())
    with tarfile.open(archive_path, "w:xz", format=tarfile.PAX_FORMAT) as archive:
        for item in entries:
            archive.add(item, arcname=item.relative_to(source_dir).as_posix(), recursive=False)
    return len([item for item in entries if item.is_file()])


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"Missing source archive: {SOURCE}")
    if not VIEWER_DIR.is_dir():
        raise SystemExit(f"Missing viewer assets: {VIEWER_DIR}")
    for required in ("photo-viewer.js", "photo-viewer.css"):
        if not (VIEWER_DIR / required).is_file():
            raise SystemExit(f"Missing viewer asset: {required}")

    source_hash = sha256(SOURCE)
    with tempfile.TemporaryDirectory(prefix="site-v15-next-") as tmp:
        work = Path(tmp) / "site"
        source_members = safe_extract(SOURCE, work)

        pages = []
        for variant in VARIANTS:
            for month_file in MONTHS:
                page = work / variant / month_file
                if not page.is_file():
                    raise RuntimeError(f"Required monthly page is missing: {variant}/{month_file}")
                inject_assets(
                    page,
                    "../site-v15/photo-viewer.css",
                    "../site-v15/photo-viewer.js",
                )
                pages.append(f"{variant}/{month_file}")

        target_assets = work / "site-v15"
        if target_assets.exists():
            raise RuntimeError("site-v15 already exists in source archive; refusing to overwrite")
        shutil.copytree(VIEWER_DIR, target_assets)

        css = (target_assets / "photo-viewer.css").read_text(encoding="utf-8")
        js = (target_assets / "photo-viewer.js").read_text(encoding="utf-8")
        if "rgba(5, 7, 12, .80)" not in css:
            raise RuntimeError("Viewer backdrop must retain 20% transparency")
        if "data-viewer-action=\"fit\"" not in js or "Escape" not in js:
            raise RuntimeError("Viewer controls/keyboard close checks failed")

        for relative in pages:
            html = (work / relative).read_text(encoding="utf-8")
            if CSS_MARKER not in html or JS_MARKER not in html:
                raise RuntimeError(f"Viewer assets not referenced by {relative}")

        OUTPUT.unlink(missing_ok=True)
        member_count = pack_site(work, OUTPUT)
        with tarfile.open(OUTPUT, "r:xz") as check:
            names = set(member.name.removeprefix("./").rstrip("/") for member in check.getmembers())
        for required in ("index.html", "cosmic/index.html", "site-v15/photo-viewer.js", "site-v15/photo-viewer.css"):
            if required not in names:
                raise RuntimeError(f"Output archive missing {required}")

        report = {
            "version": "site-v15-next",
            "source_archive": SOURCE.name,
            "source_sha256": source_hash,
            "output_archive": OUTPUT.name,
            "output_sha256": sha256(OUTPUT),
            "source_file_count": source_members,
            "output_file_count": member_count,
            "monthly_pages_with_v11_viewer": len(pages),
            "monthly_pages": pages,
            "viewer_source": "v11 photo-viewer prototype from project Dropbox archive",
            "overlay_opacity": 0.80,
            "overlay_transparency": 0.20,
            "checks": {
                "tar_xz_integrity": "passed",
                "all_36_monthly_pages_reference_viewer": "passed",
                "fit_and_escape_controls_present": "passed",
                "v14_source_archive_preserved": "passed",
            },
        }
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"archive": OUTPUT.name, "sha256": sha256(OUTPUT), "report": REPORT.name}, ensure_ascii=False))


if __name__ == "__main__":
    main()
