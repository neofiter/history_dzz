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
if "Игра «Взгляд из космоса»" in html:
    print(f"Game link already present: {target.relative_to(root)}")
    raise SystemExit(0)

button = """
<section class="game-entry-link" aria-label="Настольная игра">
  <a href="https://neofiter.github.io/history_dzz/game/index.html">Игра «Взгляд из космоса»</a>
</section>
<style>
.game-entry-link{display:flex;justify-content:center;margin:2rem auto 3rem;padding:0 1rem}
.game-entry-link a{display:inline-flex;align-items:center;justify-content:center;min-height:54px;padding:14px 28px;border-radius:16px;text-decoration:none;text-align:center;font-weight:700;letter-spacing:.02em;color:#fff;background:linear-gradient(120deg,#123b70,#087eaa 55%,#164b86);border:1px solid rgba(126,205,255,.55);box-shadow:0 8px 26px rgba(0,0,0,.24);transition:filter .2s ease,transform .2s ease}
.game-entry-link a:hover{filter:brightness(1.13);transform:translateY(-2px)}
@media(max-width:600px){.game-entry-link a{width:100%;padding:14px 16px}}
</style>
"""
if re.search(r"</main\s*>", html, re.I):
    html = re.sub(r"</main\s*>", button + "\n</main>", html, count=1, flags=re.I)
elif re.search(r"</body\s*>", html, re.I):
    html = re.sub(r"</body\s*>", button + "\n</body>", html, count=1, flags=re.I)
else:
    raise SystemExit(f"No insertion point found in {target}")
target.write_text(html, encoding="utf-8")
print(f"Inserted game link in {target.relative_to(root)}")
