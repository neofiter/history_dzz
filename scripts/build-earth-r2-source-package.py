#!/usr/bin/env python3
"""Build a no-media preparation package for site release 18.0 and game 18.0.3.8."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import tempfile
import zipfile

BASE_ARCHIVE = Path("release-inbox/v17.9/site-source-v17.9-review.tar.xz")
OUT_DIR = Path("release-inbox/v18.0")
OUT_ZIP = OUT_DIR / "earth-r2-prepared-site-v18.0-game-v18.0.3.8-no-media.zip"
OUT_SHA = OUT_DIR / "earth-r2-prepared-site-v18.0-game-v18.0.3.8-no-media.zip.sha256"

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    if not BASE_ARCHIVE.is_file():
        raise SystemExit(f"Published v17.9 source archive is missing: {BASE_ARCHIVE}")
    subprocess.run(["xz", "-t", str(BASE_ARCHIVE)], check=True)

    with tempfile.TemporaryDirectory(prefix="earth-r2-v18.0-") as tmp:
        tmp_path = Path(tmp)
        site = tmp_path / "site"
        site.mkdir()
        subprocess.run(["tar", "-xJf", str(BASE_ARCHIVE), "--strip-components=1", "-C", str(site)], check=True)

        required = [
            site / "index.html",
            site / "cosmic" / "index.html",
            site / "collections" / "index.html",
        ]
        for path in required:
            if not path.is_file():
                raise SystemExit(f"Published site source is incomplete: {path}")

        game = tmp_path / "game"
        shutil.copytree(
            Path("game"),
            game,
            ignore=shutil.ignore_patterns("cards", "photos", "achievements")
        )
        shutil.copytree(game, site / "game")

        subprocess.run(["python3", "scripts/inject-game-link.py", str(site)], check=True)

        js = site / "game" / "assets" / "js" / "earth-half-hour-clock.js"
        css = site / "game" / "assets" / "css" / "site-global-theme.css"
        html = site / "game" / "index.html"
        sw = site / "game" / "sw.js"
        for path in (js, css, html, sw):
            if not path.is_file():
                raise SystemExit(f"Prepared site missing expected file: {path}")

        js_text = js.read_text(encoding="utf-8")
        html_text = html.read_text(encoding="utf-8")
        css_text = css.read_text(encoding="utf-8")
        sw_text = sw.read_text(encoding="utf-8")

        if "history-dzz-independent-loader.neofiter.workers.dev/earth/variant/" not in js_text:
            raise SystemExit("Earth WebP Worker endpoint not found in packaged game JS")
        if "history-dzz-independent-loader.neofiter.workers.dev/earth/frame/" not in js_text:
            raise SystemExit("PNG fallback Worker endpoint not found in packaged game JS")
        if "picture" not in js_text or "512.webp 512w" not in js_text:
            raise SystemExit("Responsive picture/srcset configuration is missing")
        if "SITE V18.0 / GAME 18.0.3.8" not in css_text:
            raise SystemExit("Responsive Earth CSS marker not found")
        if 'data-earth-clock="v18.0-r2"' not in html_text:
            raise SystemExit("Updated Earth script reference not found in game/index.html")
        if "vzglyad-18.0.3.8-site18-r2" not in sw_text:
            raise SystemExit("Updated service-worker cache key not found")
        if not (site / "index.html").is_file() or not (site / "cosmic" / "index.html").is_file():
            raise SystemExit("Root site pages disappeared after assembly")

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        if OUT_ZIP.exists():
            OUT_ZIP.unlink()
        with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for path in sorted(site.rglob("*")):
                if not path.is_file():
                    continue
                relative = path.relative_to(site).as_posix()
                # MIN is distributed separately and must not enter this core archive.
                if relative.startswith("assets/min/"):
                    continue
                z.write(path, relative)

        with zipfile.ZipFile(OUT_ZIP, "r") as z:
            bad = z.testzip()
            names = set(z.namelist())
            if bad:
                raise SystemExit(f"ZIP CRC check failed at {bad}")
            for must in ("index.html", "cosmic/index.html", "game/index.html", "game/assets/js/earth-half-hour-clock.js"):
                if must not in names:
                    raise SystemExit(f"ZIP is missing required path: {must}")
            if any(name.startswith("assets/min/") for name in names):
                raise SystemExit("MIN media should not be included in this no-media package")
            if any(name.startswith("game/cards/") or name.startswith("game/photos/") for name in names):
                raise SystemExit("Game card/photo images should not be included in this no-media package")

    digest = sha256(OUT_ZIP)
    OUT_SHA.write_text(f"{digest}  {OUT_ZIP.name}\n", encoding="utf-8")
    print(f"ARCHIVE={OUT_ZIP}")
    print(f"BYTES={OUT_ZIP.stat().st_size}")
    print(f"SHA256={digest}")
    print("ZIP_TEST=passed")

if __name__ == "__main__":
    main()
