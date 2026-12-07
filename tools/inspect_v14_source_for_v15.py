#!/usr/bin/env python3
from pathlib import Path, PurePosixPath
import tarfile, zipfile, tempfile, json

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site-source-v14-full.tar.xz"
OUT = Path("/tmp/v14-source-inspection.zip")

if not SOURCE.is_file():
    raise SystemExit("Missing site-source-v14-full.tar.xz")
with tempfile.TemporaryDirectory(prefix="v14-source-inspect-") as td:
    dest = Path(td) / "site"
    dest.mkdir()
    with tarfile.open(SOURCE, "r:xz") as tf:
        members = tf.getmembers()
        for m in members:
            p = PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts:
                raise SystemExit(f"Unsafe archive path: {m.name}")
        tf.extractall(dest, filter="data")
    files = sorted(p for p in dest.rglob("*") if p.is_file())
    required = [
        dest/"cosmic/index.html",
        dest/"cosmic/events-data.js",
        dest/"orbital/index.html",
        dest/"roscosmos/index.html",
    ]
    missing = [str(p.relative_to(dest)) for p in required if not p.is_file()]
    if missing:
        raise SystemExit("Missing required source files: " + ", ".join(missing))
    manifest = {
        "source_archive": SOURCE.name,
        "archive_members": len(members),
        "extracted_files": len(files),
        "html": [str(p.relative_to(dest)) for p in files if p.suffix.lower()==".html"],
        "js": [str(p.relative_to(dest)) for p in files if p.suffix.lower()==".js"],
        "css": [str(p.relative_to(dest)) for p in files if p.suffix.lower()==".css"],
    }
    (dest/"_v15_inspection_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    with zipfile.ZipFile(OUT,"w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(dest.rglob("*")):
            if p.is_file():
                info = zipfile.ZipInfo(p.relative_to(dest).as_posix(), date_time=(2020,1,1,0,0,0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, p.read_bytes())
print(f"Extracted {len(files)} source files; artifact={OUT}; bytes={OUT.stat().st_size}")
