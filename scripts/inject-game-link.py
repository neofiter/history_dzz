#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
collections_dir = root / "collections"
if not collections_dir.is_dir():
    raise SystemExit("Collections directory not found; refusing to publish.")

pages = sorted(collections_dir.glob("*.html"))
if not pages:
    raise SystemExit("No collection pages found; refusing to publish.")

# Match the main COSMIC page: fixed header, reserved body space and a stable
# single-row navigation. Legacy collection CSS changed the header into a
# vertical column on mobile, unlike the homepage.
header_fix = r"""<style id="v17-9-collections-header-alignment">
html{scroll-padding-top:88px}
body{padding-top:76px!important}
.top{
 position:fixed!important;top:0!important;left:0!important;right:0!important;
 width:100%!important;z-index:10000!important;align-self:auto!important;box-sizing:border-box!important;
 background:linear-gradient(90deg,#08091d 0%,#191239 50%,#080a1f 100%)!important;
 border-bottom:1px solid rgba(174,151,255,.36)!important;
 box-shadow:0 8px 40px rgba(3,3,18,.38),0 1px 0 rgba(255,255,255,.04)!important;
 -webkit-backdrop-filter:none!important;backdrop-filter:none!important
}
.topin{
 height:76px!important;min-height:76px!important;padding-top:0!important;padding-bottom:0!important;
 display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;
 align-items:center!important;justify-content:space-between!important;gap:18px!important
}
.brand{display:flex!important;align-items:center!important;flex:0 0 auto!important;white-space:nowrap!important}
.nav{
 display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;
 align-items:center!important;justify-content:flex-end!important;gap:clamp(8px,1.5vw,19px)!important;
 min-width:0!important;white-space:nowrap!important;font-size:10px!important;letter-spacing:.12em!important
}
.v16-partner-logos{display:flex!important;align-items:center!important;justify-content:flex-end!important;flex:0 1 auto!important;min-width:0!important;gap:7px!important}
.v16-partner-logos img{display:block!important;height:28px!important;width:auto!important;max-width:90px!important;object-fit:contain!important}
@media(max-width:850px){
 .v16-partner-logos{display:none!important}
 .topin{gap:12px!important}
 .nav{gap:10px!important}
}
@media(max-width:560px){
 body{padding-top:64px!important}
 html{scroll-padding-top:74px}
 .topin{height:64px!important;min-height:64px!important;gap:7px!important}
 .brand{gap:8px!important;font-size:10px!important;letter-spacing:.10em!important}
 .brandmark{width:24px!important;height:24px!important;flex:0 0 24px!important}
 .brandmark:before{width:32px!important;height:13px!important;left:-5px!important;top:4px!important}
 .nav{gap:6px!important;font-size:8px!important;letter-spacing:.045em!important}
 .nav a{white-space:nowrap!important}
}
@media(max-width:370px){
 .brand{font-size:9px!important;letter-spacing:.06em!important;gap:6px!important}
 .nav{gap:4px!important;font-size:7px!important;letter-spacing:0!important}
}
</style>"""

for page in pages:
    html = page.read_text(encoding="utf-8")
    # Repair duplicated DOCTYPEs inherited from the V17.9 archive.
    html = re.sub(r"(?:\s*<!DOCTYPE\s+html\s*>\s*)+", "<!DOCTYPE html>\n", html, count=1, flags=re.I)
    html = re.sub(
        r'<style\s+id=["\']v17-9-collections-header-alignment["\']\s*>.*?</style>\s*',
        "", html, flags=re.I | re.S
    )
    if not re.search(r"</head\s*>", html, re.I):
        raise SystemExit(f"No closing head in {page}; refusing partial repair.")
    html = re.sub(r"</head\s*>", header_fix + "\n</head>", html, count=1, flags=re.I)
    page.write_text(html, encoding="utf-8")

# Keep the game link as a native theme card on the collections index only.
index = collections_dir / "index.html"
html = index.read_text(encoding="utf-8")
game_url = "https://neofiter.github.io/history_dzz/game/index.html"
game_card = f'''
<a class="theme-card game-theme-card" href="{game_url}" aria-label="Открыть настольную игру Взгляд из космоса">
  <small>Настольная игра</small>
  <strong>Игра «Взгляд из космоса»</strong>
</a>
'''
grid = re.search(r'(<div\s+class="theme-grid"[^>]*>)(.*?)(</div\s*>)', html, re.I | re.S)
if not grid:
    raise SystemExit("Theme-card grid not found in collections/index.html; refusing to publish.")
if game_url not in grid.group(2):
    html = html[:grid.start()] + grid.group(1) + grid.group(2) + game_card + grid.group(3) + html[grid.end():]
index.write_text(html, encoding="utf-8")

print(f"Aligned header and normalized DOCTYPE on {len(pages)} collection pages; game card retained.")
