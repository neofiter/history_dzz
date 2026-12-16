#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
candidates = []
for p in root.rglob("*.html"):
    rel = p.relative_to(root).as_posix().lower()
    if "collection" in rel or "podbor" in rel:
        candidates.append(p)

if not candidates:
    for p in root.rglob("*.html"):
        data = p.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"<title>[^<]*(подборк|collection)", data, re.I):
            candidates.append(p)

if not candidates:
    raise SystemExit("Collections page not found; refusing to publish without game entry button.")

target = sorted(candidates, key=lambda p: (0 if p.name.lower() == "index.html" else 1, len(p.parts)))[0]
html = target.read_text(encoding="utf-8")

# Remove the previous standalone blue game-entry block, if present.
html = re.sub(
    r'<section class="game-entry-link".*?</section>\s*<style>.*?</style>\s*',
    '',
    html,
    count=1,
    flags=re.I | re.S,
)

game_card = '''
<a class="theme-card game-theme-card" href="https://neofiter.github.io/history_dzz/game/index.html" aria-label="Открыть настольную игру Взгляд из космоса">
  <small>Настольная игра</small>
  <strong>Игра «Взгляд из космоса»</strong>
</a>
'''

# The collections page already defines the visual language for every section
# button through .theme-grid > .theme-card. Reuse it instead of introducing
# a separate button style.
grid = re.search(r'(<div\s+class="theme-grid"[^>]*>)(.*?)(</div\s*>)', html, re.I | re.S)
if not grid:
    raise SystemExit(f"Theme-card grid not found in {target}; refusing to add a differently styled control.")

if 'href="https://neofiter.github.io/history_dzz/game/index.html"' not in grid.group(2):
    replacement = grid.group(1) + grid.group(2) + game_card + grid.group(3)
    html = html[:grid.start()] + replacement + html[grid.end():]

target.write_text(html, encoding="utf-8")
print(f"Game entry uses the native .theme-card design in {target.relative_to(root)}")
