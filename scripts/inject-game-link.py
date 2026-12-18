#!/usr/bin/env python3
from pathlib import Path
import os
import re, sys

root = Path(sys.argv[1])
collections_dir = root / 'collections'
home_path = root / 'cosmic' / 'index.html'
if not home_path.is_file() or not collections_dir.is_dir():
    raise SystemExit('Missing v17.9 homepage or collections directory.')
home = home_path.read_bytes().decode('utf-8', errors='strict')
header_match = re.search(r'<header\b[^>]*class=["\']top["\'][^>]*>.*?</header\s*>', home, re.I | re.S)
if not header_match:
    raise SystemExit('Could not locate the authoritative homepage header.')

# Clone the homepage header exactly; change only relative destinations for the
# collections directory. Structure, classes, attributes, and logo order remain identical.
header = header_match.group(0)
header = header.replace('href="index.html"', 'href="../cosmic/index.html"')
header = header.replace('href="month-11.html"', 'href="../cosmic/month-11.html"')
header = header.replace('href="../collections/index.html"', 'href="index.html"')
header = header.replace('href="search.html"', 'href="../cosmic/search.html"')
header = header.replace('src="assets/logos/', 'src="../cosmic/assets/logos/')

# This is the same header rule set as cosmic/index.html, scoped only to the
# header wrapper so that the collection page's content .wrap is not affected.
# The shared v17.9 global stylesheet is loaded after this block and retains its
# exact 850/700/650/560/370px responsive behavior (including mobile logo/nav grid).
header_css = r'''<style id="v17.9-exact-home-header">
/* Direct copy of the COSMIC ATLAS v17.9 homepage header parameters. */
.top .wrap{max-width:1240px;margin:auto;padding:0 32px}
.top .topin{height:76px;display:flex;align-items:center;justify-content:space-between;gap:0;flex-direction:row;min-height:0;padding-top:0;padding-bottom:0}
.top .brand{font:700 13px Arial,sans-serif;letter-spacing:.24em;text-transform:uppercase;display:flex;align-items:center;gap:12px}
.top .nav{display:flex;gap:23px;flex-wrap:nowrap;font:10px Arial,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:var(--muted)}
.top .v16-partner-logos{display:flex;align-items:center;justify-content:flex-end;gap:12px;flex:0 1 auto}
.top .v16-partner-logos img{display:block;height:36px;width:auto;max-width:145px;object-fit:contain;background:#fff;padding:3px 6px;border-radius:7px;box-sizing:border-box}
@media(max-width:850px){.top .v16-partner-logos{gap:7px}.top .v16-partner-logos img{height:28px;max-width:110px}}
@media(max-width:700px){.top .v16-partner-logos{gap:5px}.top .v16-partner-logos img{height:23px;max-width:66px;padding:2px 4px}}
@media(max-width:560px){.top .wrap{padding:0 16px}.top .topin{height:64px}.top .nav{gap:12px;font-size:9px}}
</style>
'''

# Known UTF-8 mojibake signatures. These are checked in addition to strict UTF-8
# decoding and replacement-character checks, without rewriting legitimate text.
MOJIBAKE = ('\ufffd', 'Рџ', 'Рё', 'Р°', 'Рµ', 'РЎ', 'Ð°', 'Ñ€', 'Ã', 'â€', '╨', '╤')
files = sorted(collections_dir.glob('*.html'))
if len(files) != 9:
    raise SystemExit(f'Expected the collections index plus 8 thematic pages; found {len(files)}.')

for page in files:
    raw = page.read_bytes()
    try:
        text = raw.decode('utf-8', errors='strict')
    except UnicodeDecodeError as exc:
        raise SystemExit(f'Non-UTF-8 content in {page.name}: {exc}')
    bad = {mark: text.count(mark) for mark in MOJIBAKE if mark in text}
    if bad:
        raise SystemExit(f'Possible mojibake in {page.name}: {bad}')
    if '\x00' in text:
        raise SystemExit(f'NUL byte found in {page.name}')

    # Collapse adjacent duplicate DOCTYPE declarations at the file start.
    text = re.sub(r'\A\s*(?:<!doctype\s+html\s*>\s*)+', '<!DOCTYPE html>\n', text, count=1, flags=re.I)
    if not re.match(r'\A<!DOCTYPE html>', text, re.I):
        text = '<!DOCTYPE html>\n' + text.lstrip()
    text = re.sub(r'\A(<!DOCTYPE html>\s*)(?:<!doctype\s+html\s*>\s*)+', r'\1', text, count=1, flags=re.I)

    # Replace any prior one-off header CSS patches, including the previous
    # custom alignment override, then install the homepage-matched header block.
    text = re.sub(r'<style\s+id=["\'](?:v17-9-collections-header-alignment|v17\.9-exact-home-header|v17\.9-collections-body-offset-fix)["\']\s*>.*?</style>\s*', '', text, flags=re.I | re.S)

    # The archive is the canonical v17.9 source. Replace only the header element.
    text, n = re.subn(r'<header\b[^>]*class=["\']top["\'][^>]*>.*?</header\s*>', lambda _m: header, text, count=1, flags=re.I | re.S)
    if n != 1:
        raise SystemExit(f'Expected exactly one header to replace in {page.name}, found {n}.')
    if re.search(r'<header\b[^>]*class=["\']top["\'][^>]*>.*?</header\s*>', text, re.I | re.S) is None:
        raise SystemExit(f'Header replacement validation failed in {page.name}.')

    # Insert the copied header CSS immediately before the same global theme CSS
    # imported by the homepage. This preserves the homepage's responsive rules.
    global_link = re.compile(r'(<link\b(?=[^>]*rel=["\']stylesheet["\'])(?=[^>]*href=["\']\.\./cosmic/assets/css/site-global-theme\.css["\'])[^>]*>)', re.I)
    if 'site-global-theme.css' not in text:
        raise SystemExit(f'Missing shared v17.9 theme stylesheet in {page.name}.')
    if not global_link.search(text):
        raise SystemExit(f'Could not identify shared theme stylesheet link in {page.name}.')
    body_offset_fix_css = r'''<style id="v17.9-collections-body-offset-fix">
/* The shared stylesheet reserves an obsolete 80px mobile top offset.
   These pages use a sticky header, so clear that offset after the global CSS. */
body[data-page="collection"],body[data-page="thematic-collection"]{padding-top:0!important}
</style>
'''
    text = global_link.sub(lambda m: header_css + m.group(1) + body_offset_fix_css, text, count=1)

    # Ensure a single UTF-8 declaration and a single document skeleton.
    charset_matches = list(re.finditer(r'<meta\b[^>]*charset\s*=\s*["\']?([^\s"\'/ >]+)', text, re.I))
    if len(charset_matches) == 0:
        text = re.sub(r'<head\b[^>]*>', lambda m: m.group(0) + '\n<meta charset="utf-8"/>', text, count=1, flags=re.I)
    elif len(charset_matches) > 1:
        for match in reversed(charset_matches[1:]):
            tag_start = text.rfind('<meta', 0, match.start())
            tag_end = text.find('>', match.end())
            if tag_start >= 0 and tag_end >= 0:
                text = text[:tag_start] + text[tag_end+1:]
        first = re.search(r'<meta\b[^>]*charset\s*=\s*["\']?([^\s"\'/ >]+)', text, re.I)
        if first and first.group(1).lower() != 'utf-8':
            text = text[:first.start(1)] + 'utf-8' + text[first.end(1):]
    else:
        m = charset_matches[0]
        if m.group(1).lower() != 'utf-8':
            text = text[:m.start(1)] + 'utf-8' + text[m.end(1):]

    if len(re.findall(r'<!doctype\s+html\s*>', text, re.I)) != 1:
        raise SystemExit(f'DOCTYPE validation failed in {page.name}.')
    if len(re.findall(r'<html\b', text, re.I)) != 1 or len(re.findall(r'<head\b', text, re.I)) != 1 or len(re.findall(r'</head\s*>', text, re.I)) != 1 or len(re.findall(r'<body\b', text, re.I)) != 1:
        raise SystemExit(f'HTML document structure validation failed in {page.name}.')
    if len(re.findall(r'<style\s+id=["\']v17\.9-exact-home-header["\']', text, re.I)) != 1:
        raise SystemExit(f'Header CSS insertion validation failed in {page.name}.')
    if len(re.findall(r'<style\s+id=["\']v17\.9-collections-body-offset-fix["\']', text, re.I)) != 1:
        raise SystemExit(f'Collection body offset fix insertion validation failed in {page.name}.')
    if re.search(r'<link[^>]+site-global-theme\.css[^>]*>\s*<style id="v17\.9-collections-body-offset-fix"', text, re.I) is None:
        raise SystemExit(f'Collection body offset fix must follow the global stylesheet in {page.name}.')

    page.write_bytes(text.encode('utf-8'))

print(f'Applied the homepage header and cleared the mobile body offset on {len(files)} collection pages; UTF-8, document structure, and DOCTYPE checks passed. Game files were not touched.')

# Preserve the game entry as an ordinary theme card on the collections index.
index = collections_dir / 'index.html'
index_text = index.read_bytes().decode('utf-8', errors='strict')
game_url = 'https://neofiter.github.io/history_dzz/game/index.html'
game_card = f"""
<a class="theme-card game-theme-card" href="{game_url}" aria-label="Открыть настольную игру Взгляд из космоса">
  <small>Настольная игра</small>
  <strong>Игра «Взгляд из космоса»</strong>
</a>
"""
grid = re.search(r'(<div\s+class="theme-grid"[^>]*>)(.*?)(</div\s*>)', index_text, re.I | re.S)
if not grid:
    raise SystemExit("Theme-card grid not found in collections/index.html; refusing to publish without game entry.")
if game_url not in grid.group(2):
    index_text = index_text[:grid.start()] + grid.group(1) + grid.group(2) + game_card + grid.group(3) + index_text[grid.end():]
index.write_bytes(index_text.encode('utf-8'))


# Shared width-only header adaptation. Keep the existing desktop row and the
# already-established <=650px mobile grid exactly as they are; scale only the
# horizontal footprint between 651px and 1200px.
HEADER_WIDTH_CSS = r"""/* HEADER_WIDTH_ADAPTATION_V1
   Width-responsive sizing only. No change to ordering, layout mode,
   header position, row height, or vertical spacing. */
@media (min-width: 651px) and (max-width: 1200px) {
  .top .wrap {
    padding-left: clamp(14px, 2.6vw, 32px) !important;
    padding-right: clamp(14px, 2.6vw, 32px) !important;
  }
  .top .topin > .brand {
    min-width: 0 !important;
    flex: 0 1 auto !important;
    gap: clamp(5px, .7vw, 10px) !important;
    font-size: clamp(9px, 1.08vw, 13px) !important;
    letter-spacing: clamp(.06em, .14vw, .24em) !important;
  }
  .top .topin > .brand > span:not(.brandmark) {
    min-width: 0 !important;
    white-space: nowrap !important;
  }
  .top .topin > .brand .brandmark {
    width: clamp(20px, 2.5vw, 28px) !important;
    height: clamp(20px, 2.5vw, 28px) !important;
    min-width: clamp(20px, 2.5vw, 28px) !important;
    flex: 0 0 auto !important;
  }
  .top .topin > .brand .brandmark:before {
    width: clamp(27px, 3.4vw, 38px) !important;
    height: clamp(11px, 1.35vw, 15px) !important;
    left: clamp(-6px, -.5vw, -4px) !important;
    top: clamp(4px, .45vw, 5px) !important;
  }
  .top .topin > .nav {
    min-width: 0 !important;
    flex: 0 1 auto !important;
    gap: clamp(4px, .9vw, 12px) !important;
    font-size: clamp(8px, .9vw, 10px) !important;
    letter-spacing: clamp(.04em, .11vw, .18em) !important;
  }
  .top .topin > .nav > a {
    min-width: 0 !important;
    flex: 0 1 auto !important;
    white-space: nowrap !important;
  }
  .top .topin > .v16-partner-logos {
    min-width: 0 !important;
    flex: 0 1 auto !important;
    gap: clamp(3px, .5vw, 8px) !important;
  }
  .top .topin > .v16-partner-logos > a {
    min-width: 0 !important;
    flex: 0 1 auto !important;
  }
  .top .topin > .v16-partner-logos img {
    width: auto !important;
    height: clamp(18px, 2.4vw, 28px) !important;
    max-width: clamp(66px, 11vw, 120px) !important;
  }
}

/* Header labels use a semibold/bold weight on every viewport. */
.top .topin > .brand > span:not(.brandmark),
.top .topin > .nav > a { font-weight: 700 !important; }
"""
responsive_css_path = root / 'assets' / 'css' / 'header-width-adaptation.css'
responsive_css_path.parent.mkdir(parents=True, exist_ok=True)
responsive_css_path.write_text(HEADER_WIDTH_CSS, encoding='utf-8')

header_pages = []
for page in sorted(root.rglob('*.html')):
    page_text = page.read_bytes().decode('utf-8', errors='strict')
    if not re.search(r'<header\b[^>]*class=["\'][^"\']*\btop\b[^"\']*["\']', page_text, re.I):
        continue
    relative_css = Path(os.path.relpath(responsive_css_path, page.parent)).as_posix()
    # Remove previous copies by href or marker; tolerate any attribute ordering.
    page_text = re.sub(
        r'<link\b(?=[^>]*(?:header-width-adaptation\.css|data-header-width-adaptation))[^>]*>\s*',
        '\n', page_text, flags=re.I
    )
    link = f'<link rel="stylesheet" href="{relative_css}?v=20261218-width2" data-header-width-adaptation="v2">\n'
    page_text, link_count = re.subn(r'</head\s*>', lambda match: link + match.group(0), page_text, count=1, flags=re.I)
    if link_count != 1:
        raise SystemExit(f'Could not insert responsive header CSS in {page}.')
    header_links = re.findall(r'<link\b(?=[^>]*data-header-width-adaptation=["\']v2["\'])[^>]*>', page_text, re.I)
    if len(header_links) != 1:
        raise SystemExit(f'Responsive header CSS link count failed in {page}: found {len(header_links)} tags.')
    page.write_bytes(page_text.encode('utf-8'))
    header_pages.append(page)

if len(header_pages) < 24:
    raise SystemExit(f'Expected at least 24 pages with the shared header; found {len(header_pages)}.')

print(
    f'Applied shared width-only header adaptation to {len(header_pages)} pages. '
    'Existing element order, layout modes, header positioning and vertical spacing were preserved.'
)
