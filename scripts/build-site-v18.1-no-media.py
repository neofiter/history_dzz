#!/usr/bin/env python3
"""Build a reproducible site 18.1 no-media package from the current GitHub Pages source."""
from __future__ import annotations

from html import escape
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
import hashlib
import mimetypes
import re
import shutil
import subprocess
import tempfile
import zipfile

SITE_VERSION = "18.1"
BASE_MAIN_COMMIT = "06ecdfa324c8f4ec931e2ece658e78249afd37e6"
PAGES_DEPLOY_COMMIT = "b0bb21a83df114462a91707550216cf5247a57a0"
PAGES_ARCHIVE = Path("release-inbox/v17.9/site-source-v17.9-review.tar.xz")
EARTH_JS_SOURCE = Path("scripts/earth-half-hour-clock-r2.js")
OUT_DIR = Path("release-inbox/v18.1")
PACKAGE_NAME_TEMPLATE = "site-v18.1-game-{game_version}-no-media.zip"
SHA_NAME_TEMPLATE = PACKAGE_NAME_TEMPLATE + ".sha256"
REPORT_NAME = "SITE_V18.1_BUILD_REPORT.md"

RESPONSIVE_CSS = r"""
/* SITE V18.1 — responsive Earth image variants selected from Cloudflare R2. */
#earth-clock-overlay picture {
  display: block;
  width: min(76vw, 760px, 66svh);
  max-width: 100%;
  max-height: calc(100svh - 108px);
}
#earth-clock-overlay picture img {
  display: block;
  width: 100% !important;
  max-width: 100% !important;
  max-height: inherit !important;
  height: auto !important;
  aspect-ratio: 1 / 1;
  object-fit: contain !important;
  object-position: center !important;
}
@media (max-width: 700px) {
  #earth-clock-overlay picture {
    width: min(90vw, 640px, 62svh);
    max-height: calc(100svh - 92px);
  }
}
@media (max-height: 500px) {
  #earth-clock-overlay picture {
    width: min(58vw, 58svh, 620px);
    max-height: calc(100svh - 88px);
  }
}
"""

CSS_MARKER = "SITE V18.1 — responsive Earth image variants selected from Cloudflare R2."
SCRIPT_TAG_RE = re.compile(
    r"<script\b[^>]*earth-half-hour-clock\.js[^>]*>\s*</script>",
    flags=re.IGNORECASE,
)
ICON_TAG_RE = re.compile(
    r"<link\b(?=[^>]*\brel\s*=\s*['\"][^'\"]*(?:icon|apple-touch-icon)[^'\"]*['\"])[^>]*>",
    flags=re.IGNORECASE,
)

class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link":
            return
        data = {str(k).lower(): (v or "") for k, v in attrs}
        rel = set(data.get("rel", "").lower().split())
        if "icon" in rel or "apple-touch-icon" in rel:
            self.links.append(data)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def collect_main_icon(site: Path):
    # The root entry page is the public site URL; COSMIC is the content-page fallback.
    for page in (site / "index.html", site / "cosmic" / "index.html"):
        if not page.is_file():
            continue
        parser = LinkCollector()
        parser.feed(page.read_text(encoding="utf-8"))
        candidates = []
        for link in parser.links:
            href = link.get("href", "").strip()
            if not href:
                continue
            url = urlsplit(href)
            if url.scheme or url.netloc or href.startswith("data:") or not url.path:
                continue
            local = unquote(url.path)
            target = (site / local.lstrip("/")) if local.startswith("/") else (page.parent / local)
            target = target.resolve()
            try:
                target.relative_to(site.resolve())
            except ValueError:
                continue
            if target.is_file():
                ext = target.suffix.lower()
                rel = link.get("rel", "").lower()
                preference = 0 if ext == ".ico" else 1 if ext == ".svg" else 2 if "icon" in rel else 3
                candidates.append((preference, target, link, page))
        if candidates:
            candidates.sort(key=lambda x: x[0])
            return candidates[0]
    fallback = site / "favicon.ico"
    if fallback.is_file():
        return (0, fallback.resolve(), {"rel": "icon", "type": "image/x-icon", "sizes": "any"}, site / "index.html")
    raise SystemExit("Main site favicon was not found from index.html or cosmic/index.html.")

def patch_game_favicon(game: Path, site: Path):
    _, source_icon, original_link, source_page = collect_main_icon(site)
    ext = source_icon.suffix.lower() or ".ico"
    if ext not in (".ico", ".png", ".svg", ".webp", ".jpg", ".jpeg"):
        ext = ".ico"
    favicon_name = "site-main-favicon" + ext
    target = game / favicon_name
    shutil.copyfile(source_icon, target)
    digest = sha256_file(source_icon)

    game_html = game / "index.html"
    content = game_html.read_text(encoding="utf-8")
    icon_type = original_link.get("type") or mimetypes.guess_type(favicon_name)[0] or "image/x-icon"
    new_tag = f'<link rel="icon" href="{favicon_name}" type="{escape(icon_type)}" sizes="any">'
    content = ICON_TAG_RE.sub("", content)
    if "</head>" not in content.lower():
        raise SystemExit("game/index.html has no closing head tag for the shared favicon.")
    content = re.sub(r"</head>", "  " + new_tag + "\n</head>", content, count=1, flags=re.IGNORECASE)
    content = "\\n".join(line.rstrip() for line in content.splitlines()) + "\\n"
    game_html.write_text(content, encoding="utf-8")

    old_icon = game / "favicon.ico"
    if old_icon.exists() and old_icon.name != favicon_name:
        old_icon.unlink()

    return {
        "source_page": source_page.relative_to(site).as_posix() if source_page.is_relative_to(site) else "site-root",
        "source_path": source_icon.relative_to(site).as_posix(),
        "game_path": "game/" + favicon_name,
        "filename": favicon_name,
        "sha256": digest,
        "bytes": target.stat().st_size,
    }

def patch_earth_script_tags(site: Path) -> int:
    count = 0
    for html in site.rglob("*.html"):
        content = html.read_text(encoding="utf-8")
        matches = list(SCRIPT_TAG_RE.finditer(content))
        if not matches:
            continue
        for match in reversed(matches):
            tag = match.group(0)
            tag = re.sub(
                r"(earth-half-hour-clock\.js)(?:\?[^\"']*)?",
                r"\1?v=18.1-earth-r2",
                tag,
            )
            if re.search(r"\bdata-earth-clock\s*=", tag, flags=re.IGNORECASE):
                tag = re.sub(
                    r'(data-earth-clock\s*=\s*)["\'][^"\']*["\']',
                    r'\1"v18.1-r2"',
                    tag,
                    flags=re.IGNORECASE,
                )
            else:
                tag = tag.replace("<script", '<script data-earth-clock="v18.1-r2"', 1)
            content = content[:match.start()] + tag + content[match.end():]
            count += 1
        html.write_text(content, encoding="utf-8")
    return count

def verify_earth_script_paths(site: Path, expected_count: int):
    count = 0
    for html in site.rglob("*.html"):
        content = html.read_text(encoding="utf-8")
        for match in SCRIPT_TAG_RE.finditer(content):
            count += 1
            tag = match.group(0)
            src = re.search(r'\bsrc\s*=\s*["\']([^"\']+)["\']', tag, flags=re.IGNORECASE)
            if not src:
                raise SystemExit(f"Earth script tag has no src: {html}")
            parsed = urlsplit(src.group(1))
            if parsed.scheme or parsed.netloc:
                raise SystemExit(f"Earth JS must be local to the site build: {html} -> {src.group(1)}")
            local_path = unquote(parsed.path)
            target = (html.parent / local_path).resolve()
            try:
                target.relative_to(site.resolve())
            except ValueError:
                raise SystemExit(f"Earth JS path escapes the site root: {html} -> {src.group(1)}")
            if not target.is_file():
                raise SystemExit(f"Broken Earth JS path: {html} -> {src.group(1)}")
            if "v=18.1-earth-r2" not in tag or 'data-earth-clock="v18.1-r2"' not in tag:
                raise SystemExit(f"Earth JS cache revision is stale: {html}")
    if count != expected_count:
        raise SystemExit(f"Expected {expected_count} Earth script tags, found {count}")

def append_responsive_css(path: Path):
    content = path.read_text(encoding="utf-8")
    if CSS_MARKER not in content:
        path.write_text(content.rstrip() + "\n\n" + RESPONSIVE_CSS, encoding="utf-8")

def update_game_refs(game: Path, game_version: str, favicon_name: str):
    html = game / "index.html"
    content = html.read_text(encoding="utf-8")
    matches = list(SCRIPT_TAG_RE.finditer(content))
    if len(matches) != 1:
        raise SystemExit(f"Expected one Earth script tag in game/index.html, found {len(matches)}.")
    for match in reversed(matches):
        tag = match.group(0)
        tag = re.sub(
            r"(earth-half-hour-clock\.js)(?:\?[^\"']*)?",
            r"\1?v=18.1-earth-r2",
            tag,
        )
        tag = re.sub(
            r'(data-earth-clock\s*=\s*)["\'][^"\']*["\']',
            r'\1"v18.1-r2"',
            tag,
            flags=re.IGNORECASE,
        )
        content = content[:match.start()] + tag + content[match.end():]
    content = re.sub(
        r'(["\']assets/css/site-global-theme\.css\?v=)[^"\']+',
        r"\g<1>18.1-earth-r2",
        content,
    )
    html.write_text(content, encoding="utf-8")

    sw = game / "sw.js"
    sw_text = sw.read_text(encoding="utf-8")
    sw_text, cache_count = re.subn(
        r"const CACHE\s*=\s*(['\"])[^'\"]+\1\s*;",
        f"const CACHE='vzglyad-{game_version}-site18.1-earth-r2';",
        sw_text,
        count=1,
    )
    if cache_count != 1:
        raise SystemExit("Could not update game service-worker cache key.")
    sw_text = re.sub(
        r"(\./assets/js/earth-half-hour-clock\.js\?v=)[^'\"]+",
        r"\g<1>18.1-earth-r2",
        sw_text,
    )
    sw_text = re.sub(
        r"(\./assets/css/site-global-theme\.css\?v=)[^'\"]+",
        r"\g<1>18.1-earth-r2",
        sw_text,
    )
    sw_text = sw_text.replace("'./favicon.ico'", f"'./{favicon_name}'")
    sw_text = sw_text.replace('"./favicon.ico"', f'"./{favicon_name}"')
    sw.write_text(sw_text, encoding="utf-8")

def is_media_path(relative: str) -> bool:
    parts = PurePosixPath(relative).parts
    prefixes = (
        ("assets", "min"),
        ("assets", "big"),
        ("min",),
        ("big",),
        ("game", "cards"),
        ("game", "photos"),
        ("assets", "earth", "half-hour"),
        ("cosmic", "assets", "earth", "half-hour"),
        ("game", "assets", "earth", "half-hour"),
    )
    return any(parts[:len(prefix)] == prefix for prefix in prefixes)

def patch_pages_workflow():
    path = Path(".github/workflows/deploy-pages.yml")
    if not path.is_file():
        raise SystemExit("deploy-pages.yml is missing.")
    content = path.read_text(encoding="utf-8")
    archive = "release-inbox/v18.1/site-v18.1-game-18.0.3.9-no-media.zip"

    if archive not in content:
        content = content.replace(
            "      - site-source.zip\n",
            "      - site-source.zip\n      - " + archive + "\n",
            1,
        )
    content = content.replace(
        "mkdir -p _site release-inbox/v17.9",
        "mkdir -p _site release-inbox/v17.9 release-inbox/v18.1",
        1,
    )
    if "V181_ARCHIVE=" not in content:
        content = content.replace(
            '          V179_ARCHIVE="release-inbox/v17.9/site-source-v17.9-review.tar.xz"\n',
            '          V179_ARCHIVE="release-inbox/v17.9/site-source-v17.9-review.tar.xz"\n'
            '          V181_ARCHIVE="' + archive + '"\n',
            1,
        )
    old = '          if [ -f "$URL_FILE" ]; then\n'
    new = (
        '          if [ -f "$V181_ARCHIVE" ]; then\n'
        '            unzip -q "$V181_ARCHIVE" -d _site\n'
        '          elif [ -f "$URL_FILE" ]; then\n'
    )
    if old in content and new not in content:
        content = content.replace(old, new, 1)
    if archive not in content or 'if [ -f "$V181_ARCHIVE" ]; then' not in content:
        raise SystemExit("Could not add the v18.1 archive as the first Pages source.")
    path.write_text(content, encoding="utf-8")

def main():
    if not PAGES_ARCHIVE.is_file():
        raise SystemExit(f"Current Pages source archive is missing: {PAGES_ARCHIVE}")
    if not EARTH_JS_SOURCE.is_file():
        raise SystemExit(f"Shared Earth JS source is missing: {EARTH_JS_SOURCE}")

    subprocess.run(["xz", "-t", str(PAGES_ARCHIVE)], check=True)
    source_sha = sha256_file(PAGES_ARCHIVE)

    repo_game = Path("game")
    game_index = repo_game / "index.html"
    if not game_index.is_file():
        raise SystemExit("Current main game/index.html is missing.")
    title = re.search(
        r"<title>[^<]*?(\d+\.\d+\.\d+(?:\.\d+)?)</title>",
        game_index.read_text(encoding="utf-8"),
        flags=re.IGNORECASE,
    )
    if not title:
        raise SystemExit("Cannot identify the current embedded game version from game/index.html.")
    game_version = title.group(1)

    with tempfile.TemporaryDirectory(prefix="site-v18.1-") as tmp:
        tmp_path = Path(tmp)
        site = tmp_path / "site"
        site.mkdir()
        subprocess.run(
            ["tar", "-xJf", str(PAGES_ARCHIVE), "--strip-components=1", "-C", str(site)],
            check=True,
        )

        required = (
            site / "index.html",
            site / "cosmic" / "index.html",
            site / "collections" / "index.html",
            site / "cosmic" / "assets" / "js" / "earth-half-hour-clock.js",
            site / "cosmic" / "assets" / "css" / "site-global-theme.css",
        )
        for path in required:
            if not path.is_file():
                raise SystemExit(f"Current Pages site source is incomplete: {path}")

        favicon_info = patch_game_favicon(repo_game, site)
        shared_js = EARTH_JS_SOURCE.read_text(encoding="utf-8")
        (repo_game / "assets" / "js" / "earth-half-hour-clock.js").write_text(shared_js, encoding="utf-8")
        append_responsive_css(repo_game / "assets" / "css" / "site-global-theme.css")
        update_game_refs(repo_game, game_version, favicon_info["filename"])

        site_game = site / "game"
        if site_game.exists():
            shutil.rmtree(site_game)
        shutil.copytree(
            repo_game,
            site_game,
            ignore=shutil.ignore_patterns("cards", "photos"),
        )

        cosmic_js = site / "cosmic" / "assets" / "js" / "earth-half-hour-clock.js"
        cosmic_js.write_text(shared_js, encoding="utf-8")
        append_responsive_css(site / "cosmic" / "assets" / "css" / "site-global-theme.css")
        append_responsive_css(site_game / "assets" / "css" / "site-global-theme.css")

        inject = Path("scripts/inject-game-link.py")
        if not inject.is_file():
            raise SystemExit("scripts/inject-game-link.py is missing.")
        subprocess.run(["python3", str(inject), str(site)], check=True)

        updated = patch_earth_script_tags(site)
        expected_pages = 25  # 24 site pages plus the embedded game page.
        verify_earth_script_paths(site, expected_pages)
        if updated != expected_pages:
            raise SystemExit(f"Expected to update {expected_pages} Earth pages; updated {updated}.")

        if sha256_file(cosmic_js) != sha256_file(site_game / "assets" / "js" / "earth-half-hour-clock.js"):
            raise SystemExit("The main site and game Earth JavaScript do not match.")
        shared_js_sha = sha256_file(cosmic_js)
        for css in (
            site / "cosmic" / "assets" / "css" / "site-global-theme.css",
            site_game / "assets" / "css" / "site-global-theme.css",
        ):
            if CSS_MARKER not in css.read_text(encoding="utf-8"):
                raise SystemExit(f"Responsive Earth CSS is missing from {css}.")
        if sha256_file(site_game / favicon_info["filename"]) != favicon_info["sha256"]:
            raise SystemExit("The game favicon does not match the main site favicon.")
        if not (site_game / "achievements" / "achievements.json").is_file():
            raise SystemExit("Current game achievements mirror was not preserved.")
        if f"vzglyad-{game_version}-site18.1-earth-r2" not in (site_game / "sw.js").read_text(encoding="utf-8"):
            raise SystemExit("Game service-worker cache key did not retain the current game version.")

        (site / "SITE_VERSION.txt").write_text(
            "SITE_VERSION=18.1\n"
            f"EMBEDDED_GAME_VERSION={game_version}\n"
            f"BASE_MAIN_COMMIT={BASE_MAIN_COMMIT}\n"
            "EARTH_DELIVERY=Cloudflare R2 Worker; responsive WebP 512/1024/1600 with PNG fallback\n",
            encoding="utf-8",
        )

        # Pages workflow is updated separately; the Actions token lacks workflow-file write permission.

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        output = OUT_DIR / PACKAGE_NAME_TEMPLATE.format(game_version=game_version)
        checksum_path = OUT_DIR / SHA_NAME_TEMPLATE.format(game_version=game_version)
        if output.exists():
            output.unlink()
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(site.rglob("*")):
                if not path.is_file():
                    continue
                relative = path.relative_to(site).as_posix()
                if is_media_path(relative):
                    continue
                archive.write(path, relative)

        with zipfile.ZipFile(output, "r") as archive:
            bad = archive.testzip()
            names = set(archive.namelist())
            if bad:
                raise SystemExit(f"ZIP CRC check failed at {bad}.")
            for required_name in (
                "index.html",
                "cosmic/index.html",
                "collections/index.html",
                "game/index.html",
                "SITE_VERSION.txt",
                "cosmic/assets/js/earth-half-hour-clock.js",
                "game/assets/js/earth-half-hour-clock.js",
                "cosmic/assets/css/site-global-theme.css",
                "game/assets/css/site-global-theme.css",
                "game/achievements/achievements.json",
                "game/" + favicon_info["filename"],
            ):
                if required_name not in names:
                    raise SystemExit(f"Prepared site archive is missing {required_name}.")
            if any(is_media_path(name) for name in names):
                raise SystemExit("The no-media archive contains a forbidden media path.")

    archive_sha = sha256_file(output)
    checksum_path.write_text(f"{archive_sha}  {output.name}\n", encoding="utf-8")

    report = f"""# Site 18.1 build report

- Status: prepared on a working branch; not published.
- Branch base: main at {BASE_MAIN_COMMIT}.
- Technical site source: {PAGES_ARCHIVE.as_posix()}.
- Source archive size: {PAGES_ARCHIVE.stat().st_size} bytes.
- Source archive SHA-256: {source_sha}.
- Last confirmed successful Pages deployment source commit: {PAGES_DEPLOY_COMMIT}.
- Site version: 18.1.
- Embedded game version from current main: {game_version}.
- Earth-enabled pages updated: {updated} (24 site pages plus the game page).
- Shared Earth JS SHA-256: {shared_js_sha}.
- Main site favicon source: {favicon_info["source_page"]}/{favicon_info["source_path"]}.
- Game favicon path: {favicon_info["game_path"]}.
- Game favicon SHA-256: {favicon_info["sha256"]}.
- Game favicon byte size: {favicon_info["bytes"]}.
- Responsive delivery: Cloudflare R2 Worker; WebP variants 512/1024/1600 px, chosen from computed viewport size and device pixel ratio; original PNG is fallback.
- R2 endpoint base: https://history-dzz-independent-loader.neofiter.workers.dev/earth/
- R2 variants archive key: archives/Earth/earth-responsive-v1.zip.
- The current game/achievements/achievements.json mirror is preserved.
- Removed from package: MIN, BIG, Earth half-hour originals, game cards and game photos.
- Preserved: HTML/CSS/JS, data, fonts, partner logos, shared favicon and required interface assets.
- Prepared archive: {output.as_posix()}.
- Archive size: {output.stat().st_size} bytes.
- Archive SHA-256: {archive_sha}.
- ZIP CRC test: passed.
"""
    report_path = OUT_DIR / REPORT_NAME
    report_path.write_text(report, encoding="utf-8")
    Path("SITE_V18.1_BUILD_REPORT.md").write_text(report, encoding="utf-8")

    print(f"SITE_VERSION={SITE_VERSION}")
    print(f"GAME_VERSION={game_version}")
    print(f"EARTH_SCRIPT_TAGS_UPDATED={updated}")
    print(f"FAVICON_SOURCE={favicon_info['source_page']}/{favicon_info['source_path']}")
    print(f"FAVICON_SHA256={favicon_info['sha256']}")
    print(f"ARCHIVE={output.as_posix()}")
    print(f"ARCHIVE_BYTES={output.stat().st_size}")
    print(f"ARCHIVE_SHA256={archive_sha}")
    print("ZIP_TEST=passed")

if __name__ == "__main__":
    main()
