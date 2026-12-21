#!/usr/bin/env python3
"""Patch the extracted static site source for the staged Cloudflare R2 Earth block."""
from pathlib import Path
import os
import re
import sys

WORKER_BASE = "https://history-dzz-independent-loader.neofiter.workers.dev/earth/frame/"
VERSION = "18.1-earth-r2"
CSS_MARKER = "SITE V18.1 — responsive Earth overlay delivered from Cloudflare R2"

CSS = f"""
/* {CSS_MARKER}. */
#earth-clock-overlay{{
  top:76px!important;
  padding:clamp(8px,2vw,20px)!important;
  box-sizing:border-box!important;
}}
#earth-clock-overlay img{{
  width:min(76vw,760px,66svh)!important;
  max-width:100%!important;
  max-height:calc(100svh - 108px)!important;
  height:auto!important;
  aspect-ratio:1 / 1;
  object-fit:contain!important;
  object-position:center!important;
}}
@media(max-width:700px){{
  #earth-clock-overlay{{top:64px!important;padding:8px 10px 12px!important;}}
  #earth-clock-overlay img{{
    width:min(90vw,640px,62svh)!important;
    max-width:100%!important;
    max-height:calc(100svh - 92px)!important;
  }}
}}
@media(max-height:500px){{
  #earth-clock-overlay img{{
    width:min(58vw,58svh,620px)!important;
    max-height:calc(100svh - 88px)!important;
  }}
}}
"""

def patch_js(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    text, n = re.subn(
        r"(const\s+FRAME_BASE\s*=\s*)['\"][^'\"]+['\"]",
        lambda m: m.group(1) + "'" + WORKER_BASE + "'",
        text,
        count=1,
    )
    if n != 1 and WORKER_BASE not in original:
        raise RuntimeError(f"Could not identify FRAME_BASE in {path}")
    text = re.sub(
        r"(image\.src\s*=\s*FRAME_BASE\s*\+\s*frame\s*\+\s*['\"]\.png)(?:\?[^'\"]*)?(['\"])",
        r"\1\2",
        text,
    )
    if "image.sizes =" not in text:
        text = text.replace(
            "image.draggable = false;",
            "image.draggable = false;\n    image.width = 2000;\n    image.height = 2000;\n    image.sizes = '(max-width: 700px) 90vw, 76vw';",
            1,
        )
    text = text.replace("overlay.dataset.clock = 'v17.3';", "overlay.dataset.clock = 'v18.1-r2';")
    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False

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
        if patch_js(path):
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
                tag = re.sub(r'(data-earth-clock=)["\'][^"\']*["\']', r'\1"v18.1-r2"', tag)
                text = text[:match.start()] + tag + text[match.end():]
                script_tags += 1
        else:
            rel = os.path.relpath(js_files[0], path.parent).replace(os.sep, "/")
            tag = f'<script defer src="{rel}?v={VERSION}" data-earth-clock="v18.1-r2"></script>'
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
        "- Base site archive: release-inbox/v17.9/site-source-v17.9-review.tar.xz",
        f"- Worker frame endpoint: {WORKER_BASE}HHMM.png",
        "- Frame set: 48 local-time frames, every 30 minutes, 2000×2000 PNG.",
        "- Frame delivery: R2 archive range reads, ZIP extraction in Worker, CRC-32 and PNG signature checked before response.",
        "- Responsive presentation: CSS viewport sizing, aspect ratio preserved, object-fit: contain, mobile and short-height breakpoints.",
        "- Browser behavior: local device time, refresh check every minute, retry on load failure, immutable CDN caching.",
        "- Publication: NOT performed. Changes are isolated to work/earth-r2-prep.",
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
