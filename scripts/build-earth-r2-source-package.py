#!/usr/bin/env python3
"""Build a no-media source package for site release 18.0 and game 18.0.3.8."""
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
import tempfile
import zipfile

# The Pages workflow's technical source archive is still named v17.9.
# The project release identity documented in START_HERE.md is site v18.0.
BASE_ARCHIVE = Path("release-inbox/v17.9/site-source-v17.9-review.tar.xz")
OUT_DIR = Path("release-inbox/v18.0")
OUT_ZIP = OUT_DIR / "earth-r2-prepared-site-v18.0-game-v18.0.3.8-no-media.zip"
OUT_SHA = OUT_DIR / "earth-r2-prepared-site-v18.0-game-v18.0.3.8-no-media.zip.sha256"

RESPONSIVE_CSS = r"""
/* SITE V18.0 / GAME 18.0.3.8 — responsive Earth delivery from Cloudflare R2. */
#earth-clock-overlay picture{
  display:block;
  width:min(76vw,760px,66svh);
  max-width:100%;
  max-height:calc(100svh - 108px);
}
#earth-clock-overlay picture img{
  display:block;
  width:100%!important;
  max-width:100%!important;
  max-height:inherit!important;
  height:auto!important;
  aspect-ratio:1 / 1;
  object-fit:contain!important;
  object-position:center!important;
}
@media(max-width:700px){
  #earth-clock-overlay picture{
    width:min(90vw,640px,62svh);
    max-height:calc(100svh - 92px);
  }
}
@media(max-height:500px){
  #earth-clock-overlay picture{
    width:min(58vw,58svh,620px);
    max-height:calc(100svh - 88px);
  }
}
"""

SCRIPT_TAG_RE = re.compile(
    r"<script\b[^>]*earth-half-hour-clock\.js[^>]*>\s*</script>",
    flags=re.IGNORECASE,
)

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def patch_earth_script_tags(site: Path) -> int:
    patched_tags = 0
    for html in site.rglob("*.html"):
        try:
            content = html.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise SystemExit(f"HTML is not valid UTF-8: {html}: {exc}")
        matches = list(SCRIPT_TAG_RE.finditer(content))
        if not matches:
            continue
        for match in reversed(matches):
            tag = match.group(0)
            tag = re.sub(
                r"(earth-half-hour-clock\.js)\?[^\"']+",
                r"\1?v=18.0-earth-r2",
                tag,
            )
            tag = re.sub(
                r'(data-earth-clock=)["\'][^"\']*["\']',
                r'\1"v18.0-r2"',
                tag,
            )
            if "v=18.0-earth-r2" not in tag or 'data-earth-clock="v18.0-r2"' not in tag:
                raise SystemExit(f"Earth script tag update failed: {html}")
            content = content[:match.start()] + tag + content[match.end():]
            patched_tags += 1
        html.write_text(content, encoding="utf-8")
    return patched_tags

def verify_earth_script_paths(site: Path, expected_count: int) -> None:
    seen = 0
    for html in site.rglob("*.html"):
        content = html.read_text(encoding="utf-8")
        for match in SCRIPT_TAG_RE.finditer(content):
            seen += 1
            tag = match.group(0)
            src_match = re.search(r'\bsrc=["\']([^"\']+)["\']', tag, flags=re.IGNORECASE)
            if not src_match:
                raise SystemExit(f"Earth script tag has no src: {html}")
            src = src_match.group(1).split("?", 1)[0]
            target = (html.parent / src).resolve()
            if not target.is_file():
                raise SystemExit(f"Broken Earth script path: {html} -> {src}")
    if seen != expected_count:
        raise SystemExit(f"Expected {expected_count} Earth script tags, found {seen}")

def main():
    if not BASE_ARCHIVE.is_file():
        raise SystemExit(f"Pages source archive is missing: {BASE_ARCHIVE}")
    subprocess.run(["xz", "-t", str(BASE_ARCHIVE)], check=True)

    with tempfile.TemporaryDirectory(prefix="earth-r2-site-v18.0-") as tmp:
        tmp_path = Path(tmp)
        site = tmp_path / "site"
        site.mkdir()
        subprocess.run(
            ["tar", "-xJf", str(BASE_ARCHIVE), "--strip-components=1", "-C", str(site)],
            check=True,
        )

        required = [
            site / "index.html",
            site / "cosmic" / "index.html",
            site / "collections" / "index.html",
            site / "cosmic" / "assets" / "js" / "earth-half-hour-clock.js",
            site / "cosmic" / "assets" / "css" / "site-global-theme.css",
        ]
        for path in required:
            if not path.is_file():
                raise SystemExit(f"Site source is incomplete: {path}")

        # Copy the deployed game source without its large card/photo/achievement media.
        game = tmp_path / "game"
        shutil.copytree(
            Path("game"),
            game,
            ignore=shutil.ignore_patterns("cards", "photos", "achievements"),
        )
        shutil.copytree(game, site / "game")
        subprocess.run(["python3", "scripts/inject-game-link.py", str(site)], check=True)

        # The same Earth behavior is used by the main site (COSMIC and its
        # linked collection/calendar pages) and the embedded game.
        game_js = site / "game" / "assets" / "js" / "earth-half-hour-clock.js"
        cosmic_js = site / "cosmic" / "assets" / "js" / "earth-half-hour-clock.js"
        game_css = site / "game" / "assets" / "css" / "site-global-theme.css"
        cosmic_css = site / "cosmic" / "assets" / "css" / "site-global-theme.css"
        game_html = site / "game" / "index.html"
        game_sw = site / "game" / "sw.js"
        for path in (game_js, cosmic_js, game_css, cosmic_css, game_html, game_sw):
            if not path.is_file():
                raise SystemExit(f"Prepared site is missing expected file: {path}")

        # Use the same tested Worker-backed JS for every Earth-enabled page.
        shutil.copy2(game_js, cosmic_js)

        cosmic_css_text = cosmic_css.read_text(encoding="utf-8")
        css_marker = "SITE V18.0 / GAME 18.0.3.8 — responsive Earth delivery from Cloudflare R2."
        if css_marker not in cosmic_css_text:
            cosmic_css.write_text(
                cosmic_css_text.rstrip() + "\n\n" + RESPONSIVE_CSS,
                encoding="utf-8",
            )

        patched_tags = patch_earth_script_tags(site)
        # 24 existing site pages + the game page. Do not invent additional pages.
        expected_earth_pages = 25
        verify_earth_script_paths(site, expected_earth_pages)
        if patched_tags != expected_earth_pages:
            raise SystemExit(f"Expected to update {expected_earth_pages} Earth pages; updated {patched_tags}")

        js_text = game_js.read_text(encoding="utf-8")
        cosmic_js_text = cosmic_js.read_text(encoding="utf-8")
        game_html_text = game_html.read_text(encoding="utf-8")
        game_css_text = game_css.read_text(encoding="utf-8")
        game_sw_text = game_sw.read_text(encoding="utf-8")
        if sha256(game_js) != sha256(cosmic_js):
            raise SystemExit("Site and game Earth JavaScript do not match")
        for text, label in ((js_text, "game Earth JS"), (cosmic_js_text, "site Earth JS")):
            if "history-dzz-independent-loader.neofiter.workers.dev/earth/variant/" not in text:
                raise SystemExit(f"WebP Worker endpoint missing in {label}")
            if "history-dzz-independent-loader.neofiter.workers.dev/earth/frame/" not in text:
                raise SystemExit(f"PNG fallback Worker endpoint missing in {label}")
            if "512.webp 512w" not in text or "1024.webp 1024w" not in text or "1600.webp 1600w" not in text:
                raise SystemExit(f"Responsive srcset missing in {label}")
        if "SITE V18.0 / GAME 18.0.3.8" not in game_css_text:
            raise SystemExit("Game responsive Earth CSS marker not found")
        if css_marker not in cosmic_css.read_text(encoding="utf-8"):
            raise SystemExit("COSMIC responsive Earth CSS marker not found")
        if 'data-earth-clock="v18.0-r2"' not in game_html_text:
            raise SystemExit("Updated game Earth script reference not found")
        if "vzglyad-18.0.3.8-site18-r2" not in game_sw_text:
            raise SystemExit("Updated service-worker cache key not found")

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        if OUT_ZIP.exists():
            OUT_ZIP.unlink()
        with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for path in sorted(site.rglob("*")):
                if not path.is_file():
                    continue
                relative = path.relative_to(site).as_posix()
                # MIN/BIG and game imagery are transferred separately.
                if relative.startswith(("assets/min/", "assets/big/", "min/", "big/")):
                    continue
                z.write(path, relative)

        with zipfile.ZipFile(OUT_ZIP, "r") as z:
            bad = z.testzip()
            names = set(z.namelist())
            if bad:
                raise SystemExit(f"ZIP CRC check failed at {bad}")
            required_in_zip = (
                "index.html",
                "cosmic/index.html",
                "collections/index.html",
                "game/index.html",
                "cosmic/assets/js/earth-half-hour-clock.js",
                "game/assets/js/earth-half-hour-clock.js",
                "cosmic/assets/css/site-global-theme.css",
                "game/assets/css/site-global-theme.css",
            )
            for must in required_in_zip:
                if must not in names:
                    raise SystemExit(f"ZIP is missing required path: {must}")
            if any(name.startswith(("assets/min/", "assets/big/", "min/", "big/")) for name in names):
                raise SystemExit("MIN/BIG media must not be included in this no-media package")
            if any(name.startswith(("game/cards/", "game/photos/")) for name in names):
                raise SystemExit("Game card/photo images must not be included in this no-media package")
            if any(name.startswith("game/achievements/") for name in names):
                raise SystemExit("Game achievement mirror should not be included in this no-media source package")

    digest = sha256(OUT_ZIP)
    OUT_SHA.write_text(f"{digest}  {OUT_ZIP.name}\n", encoding="utf-8")
    print(f"ARCHIVE={OUT_ZIP}")
    print(f"BYTES={OUT_ZIP.stat().st_size}")
    print(f"SHA256={digest}")
    print(f"EARTH_SCRIPT_TAGS_UPDATED={patched_tags}")
    print("ZIP_TEST=passed")

if __name__ == "__main__":
    main()
