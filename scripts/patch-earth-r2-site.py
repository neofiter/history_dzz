#!/usr/bin/env python3
"""Patch the extracted static site source for the staged Cloudflare R2 Earth block."""
from pathlib import Path
import os
import re
import sys

WORKER_BASE = "https://history-dzz-independent-loader.neofiter.workers.dev/earth/frame/"
VERSION = "18.2-earth-r2-webp"
CSS_MARKER = "SITE V18.2 — responsive WebP Earth overlay delivered from Cloudflare R2"

CSS = f"""
/* {CSS_MARKER}. */
#earth-clock-overlay{{
  top:76px!important;
  padding:clamp(8px,2vw,20px)!important;
  box-sizing:border-box!important;
}}
#earth-clock-overlay picture{{
  display:block;
  width:min(76vw,760px,66svh);
  max-width:100%;
  max-height:calc(100svh - 108px);
}}
#earth-clock-overlay picture img{{
  display:block;
  width:100%!important;
  max-width:100%!important;
  max-height:inherit!important;
  height:auto!important;
  aspect-ratio:1 / 1;
  object-fit:contain!important;
  object-position:center!important;
}}
@media(max-width:700px){{
  #earth-clock-overlay{{top:64px!important;padding:8px 10px 12px!important;}}
  #earth-clock-overlay picture{{
    width:min(90vw,640px,62svh);
    max-height:calc(100svh - 92px);
  }}
}}
@media(max-height:500px){{
  #earth-clock-overlay picture{{
    width:min(58vw,58svh,620px);
    max-height:calc(100svh - 88px);
  }}
}}
"""

def patch_js(path: Path, source: Path) -> bool:
    data = source.read_bytes()
    changed = not path.exists() or path.read_bytes() != data
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return changed

def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: patch-earth-r2-site.py SITE_ROOT GAME_EARTH_JS")
    root = Path(sys.argv[1]).resolve()
    game_js = Path(sys.argv[2]).resolve()
    if not (root / "index.html").is_file() or not (root / "cosmic" / "index.html").is_file():
        raise SystemExit("The extracted site root is incomplete (index.html / cosmic/index.html missing).")
    if not game_js.is_file():
        raise SystemExit(f"Game Earth script missing: {game_js}")

    js_files = list(root.rglob("earth-half-hour-clock.js"))
    if not js_files:
        destination = root / "assets" / "js" / "earth-half-hour-clock.js"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(game_js.read_bytes())
        js_files = [destination]

    patched_js = 0
    for path in js_files:
        if patch_js(path, game_js):
            patched_js += 1

    html_files = list(root.rglob("*.html"))
    targets = []
    for path in html_files:
        text = path.read_text(encoding="utf-8", errors="replace")
        if "site-global-theme.css" in text or path == root / "index.html" or path == root / "cosmic" / "index.html":
            targets.append(path)
    if not targets:
        raise SystemExit("No site pages found for the Earth overlay.")

    script_tags = 0
    for path in targets:
        text = path.read_text(encoding="utf-8")
        matches = list(re.finditer(r"<script\b[^>]*earth-half-hour-clock\.js[^>]*>\s*</script>", text, flags=re.I))
        if matches:
            for match in reversed(matches):
                tag = match.group(0)
                tag = re.sub(r"([?&]v=)[^&]+", lambda m: m.group(1) + VERSION, tag)
                tag = re.sub(r'(data-earth-clock=)["\'][^"\']*["\']', r'\1"v18.2-r2-webp"', tag)
                text = text[:match.start()] + tag + text[match.end():]
                script_tags += 1
        else:
            rel = os.path.relpath(js_files[0], path.parent).replace(os.sep, "/")
            tag = f'<script defer src="{rel}?v={VERSION}" data-earth-clock="v18.2-r2-webp"></script>'
            text = re.sub(r"</head>", "  " + tag + "\n</head>", text, count=1, flags=re.I)
            script_tags += 1
        path.write_text(text, encoding="utf-8")

    css_files = []
    for path in root.rglob("*.css"):
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if path.name == "site-global-theme.css" or "#earth-clock-overlay" in content:
            css_files.append(path)
    if not css_files:
        css_path = root / "assets" / "css" / "site-global-theme.css"
        css_path.parent.mkdir(parents=True, exist_ok=True)
        css_path.write_text(CSS, encoding="utf-8")
        css_files = [css_path]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            rel = os.path.relpath(css_path, path.parent).replace(os.sep, "/")
            link = f'<link rel="stylesheet" href="{rel}?v={VERSION}">'
            if "earth-r2-responsive.css" not in text:
                text = re.sub(r"</head>", "  " + link + "\n</head>", text, count=1, flags=re.I)
                path.write_text(text, encoding="utf-8")
    else:
        for path in css_files:
            content = path.read_text(encoding="utf-8")
            if CSS_MARKER not in content:
                path.write_text(content.rstrip() + "\n\n" + CSS, encoding="utf-8")

    report = [
        "# Earth / Cloudflare R2 — staging preparation",
        "",
        "- Base site archive: Box file 2661095061451; R2 key archives/Earth/site-base/history_dzz_v18.0.2_full_site_without_min_big_game_images.zip (SHA-1 verified)",
        f"- PNG fallback endpoint: {WORKER_BASE}HHMM.png",
        "- Responsive WebP endpoints: /earth/variant/HHMM/512.webp, 1024.webp and 1600.webp.",
        "- Browser selects WebP width with srcset/sizes; PNG remains fallback.",
        "- Frame set: 48 local-time frames, every 30 minutes, 2000×2000 PNG.",
        "- Frame delivery: R2 archive range reads, ZIP extraction in Worker, CRC-32 and PNG signature checked before response.",
        "- Responsive presentation: 512/1024/1600 px WebP sources via picture/srcset, viewport sizing, aspect ratio preserved, mobile and short-height breakpoints.",
        "- Browser behavior: local device time, refresh check every minute, retry on load failure, immutable CDN caching.",
        "- Publication: NOT performed. Changes are isolated to work/earth-r2-prep.",
        "- Base archive SHA-1: 08d6791f9f9d9b53fefbfc9609b5786b6c333d5d.",
        "- Prepared archive target: release-inbox/v18.0.2/history_dzz_v18.0.2_earth_r2_prepared.zip.",
        "",
        f"- Earth JS files patched: {len(js_files)} (changed: {patched_js})",
        f"- CSS files updated: {len(css_files)}",
        f"- HTML pages updated: {len(targets)}",
        f"- Earth script tags inserted/updated: {script_tags}",
        "",
        "Original Box archives remain unchanged. The source archive is only modified in this staging branch.",
    ]
    Path("EARTH_R2_PREPARATION_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))

if __name__ == "__main__":
    main()
