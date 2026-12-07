#!/usr/bin/env python3
"""Build a versioned full-site archive with thematic collections and energy exclusion.

Inputs:
  site-source-v13-full.tar.xz
  assets/thematic_min/manifest.csv

Outputs:
  site-source-v14-full.tar.xz
  SITE_COLLECTIONS_INTEGRATION_BUILD_REPORT.json

The v13 source archive is never modified.
"""
from __future__ import annotations

import csv
import html
import json
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site-source-v13-full.tar.xz"
MANIFEST = ROOT / "assets" / "thematic_min" / "manifest.csv"
OUTPUT = ROOT / "site-source-v14-full.tar.xz"
REPORT = ROOT / "SITE_COLLECTIONS_INTEGRATION_BUILD_REPORT.json"

VARIANTS = ("cosmic", "orbital", "roscosmos")
ENERGY_MARKER = "/* FULL_SITE_GREEN_ENERGY_FILTER_V1 */"
NAV_MARKER = "data-thematic-collections-v1"
RAW_COMMIT = "c25dd216029245151253e583d78a05467d56ecf2"

EXPECTED_THEMES = {
    "goroda-bolshogo-uralskogo-koltsa": "Города Большого Уральского кольца",
    "goroda-zolotogo-koltsa": "Города Золотого кольца",
    "goroda-zolotogo-koltsa-rossii": "Города Золотого кольца России",
    "goroda-serebryanogo-ozherelya": "Города Серебряного ожерелья",
    "zagorodnye-usadby": "Загородные усадьбы",
    "kreposti-i-kremli": "Крепости и кремли",
    "monastyri": "Монастыри",
    "turisticheskie-krasoty": "Туристические красоты",
    "turisticheskie-krasoty-rossii": "Туристические красоты России",
    "radio-telescopes": "Крупнейшие радиотелескопы мира",
}

def read_manifest():
    with MANIFEST.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    if len(rows) != 279:
        raise SystemExit(f"Manifest must contain 279 rows; got {len(rows)}")
    if len({r.get("image_id") for r in rows}) != 279:
        raise SystemExit("Duplicate image IDs in thematic MIN manifest")
    tourism = [r for r in rows if r.get("collection") == "tourism"]
    radio = [r for r in rows if r.get("collection") == "radio_telescopes"]
    if len(tourism) != 239 or len(radio) != 40:
        raise SystemExit(f"Wrong collection counts: tourism={len(tourism)}, radio={len(radio)}")
    if any("энергетик" in (r.get("theme") or "").casefold() for r in rows):
        raise SystemExit("Energy images must not be in the thematic MIN package")
    excluded_calendar_ids = {"2249383537", "3859637591"}
    if any(r.get("image_id") in excluded_calendar_ids for r in rows):
        raise SystemExit("Calendar/year images must not be in thematic pages")
    for row in rows:
        for field in ("theme", "theme_slug", "image_id", "repo_path", "min_raw_url", "big_source_url"):
            if not row.get(field):
                raise SystemExit(f"Manifest field {field} is empty for {row.get('image_id')}")
        if not row["min_raw_url"].startswith("https://raw.githubusercontent.com/neofiter/history_dzz/"):
            raise SystemExit(f"MIN URL is not GitHub Raw: {row['image_id']}")
        if "roscosmos.ru/media/gallery/big/" not in row["big_source_url"]:
            raise SystemExit(f"BIG URL is not the original Roscosmos URL: {row['image_id']}")
        if not row["repo_path"].startswith("assets/thematic_min/"):
            raise SystemExit(f"Unexpected MIN repo path: {row['repo_path']}")
    return rows

def esc(value):
    return html.escape(str(value or ""), quote=True)

def page_styles():
    return r"""
:root{color-scheme:dark;--bg:#090b1d;--panel:#11152d;--panel2:#171b3b;--ink:#f4f1ff;--muted:#b0afd0;--line:#34365d;--accent:#c5a5ff;--pink:#ff9fd6;--cyan:#81e6ff}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(ellipse at 15% 0,rgba(86,83,205,.27),transparent 38%),radial-gradient(ellipse at 90% 15%,rgba(191,82,173,.15),transparent 34%),#090b1d;color:var(--ink);font:15px/1.55 Georgia,'Times New Roman',serif}
a{color:inherit;text-decoration:none}
.wrap{max-width:1320px;margin:auto;padding:0 28px}
.top{position:sticky;top:0;z-index:5;background:rgba(9,11,29,.92);backdrop-filter:blur(16px);border-bottom:1px solid rgba(197,165,255,.25)}
.topin{height:72px;display:flex;justify-content:space-between;align-items:center;gap:20px}
.brand{font:700 12px Arial,sans-serif;letter-spacing:.18em;text-transform:uppercase}
.nav{display:flex;gap:18px;flex-wrap:wrap;font:10px Arial,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.nav a:hover{color:var(--pink)}
.breadcrumb{padding:26px 0 10px;color:var(--muted);font:11px Arial,sans-serif}
.breadcrumb a{color:var(--accent)}
.hero{padding:22px 0 28px}
.eyebrow{font:10px Arial,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:var(--accent)}
h1{font-size:clamp(34px,5vw,62px);font-weight:400;line-height:1.04;letter-spacing:-.035em;margin:12px 0}
.lead{max-width:780px;color:var(--muted);font-size:16px}
.tools{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0 24px}
.pill{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:9px 16px;border:1px solid rgba(197,165,255,.42);border-radius:999px;background:rgba(29,28,69,.65);font:700 10px Arial,sans-serif;letter-spacing:.08em}
.pill:hover{border-color:var(--pink);background:rgba(75,44,100,.72)}
.theme-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;padding:12px 0 70px}
.theme-card{display:flex;flex-direction:column;gap:10px;padding:20px;border:1px solid rgba(157,135,222,.38);border-radius:20px;background:radial-gradient(ellipse at 100% 0,rgba(179,127,255,.17),transparent 65%),linear-gradient(145deg,#191b3c,#101329);min-height:146px;transition:transform .25s,border-color .25s,box-shadow .25s}
.theme-card:hover{transform:translateY(-4px);border-color:#d6a5ff;box-shadow:0 16px 38px rgba(0,0,0,.35),0 0 24px rgba(197,165,255,.12)}
.theme-card strong{font-size:19px;font-weight:400}
.theme-card small,.count{font:10px Arial,sans-serif;letter-spacing:.13em;text-transform:uppercase;color:var(--muted)}
.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;padding:10px 0 76px}
.item{overflow:hidden;border:1px solid rgba(157,135,222,.36);border-radius:20px;background:linear-gradient(145deg,#171b3b,#101329);box-shadow:0 13px 34px rgba(0,0,0,.27)}
.item-image{display:block;position:relative;overflow:hidden;background:#11152d;aspect-ratio:16/10}
.item-image img{width:100%;height:100%;display:block;object-fit:cover;transition:transform .65s ease}
.item-image:hover img{transform:scale(1.035)}
.item-caption{padding:14px 16px 16px}
.item-caption h2{font-size:18px;line-height:1.25;font-weight:400;margin:0 0 7px}
.item-caption p{font-size:12px;color:var(--muted);margin:0 0 10px}
.item-meta{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font:10px Arial,sans-serif;color:#c8bfe8;letter-spacing:.06em}
.item-meta a{color:#e4c6ff;text-decoration:underline;text-underline-offset:3px}
.foot{border-top:1px solid var(--line);padding:24px 0 40px;color:var(--muted);font:11px Arial,sans-serif}
@media(max-width:900px){.theme-grid,.gallery{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.wrap{padding:0 16px}.topin{height:auto;min-height:64px;align-items:flex-start;padding:12px 0;flex-direction:column}.nav{gap:12px}.theme-grid,.gallery{grid-template-columns:1fr}.item-image{aspect-ratio:16/10}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.theme-card,.item-image img{transition:none}}
"""

def navigation_html(rows):
    groups = []
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["theme_slug"]].append(row)
    for slug, label in EXPECTED_THEMES.items():
        items = grouped.get(slug, [])
        if not items:
            raise SystemExit(f"Theme has no images: {label}")
        groups.append((slug, label, len(items)))
    links = []
    for index, (slug, label, count) in enumerate(groups, 1):
        links.append(
            f'<a class="thematic-button" href="../collections/{esc(slug)}.html">'
            f'<span class="thematic-number">{index:02d} · {count} снимков</span>'
            f'<strong>{esc(label)}</strong><span class="thematic-arrow">Открыть подборку ↗</span></a>'
        )
    return r"""
<section class="thematic-section" id="thematic-collections" data-thematic-collections-v1 aria-labelledby="thematic-title">
  <div class="thematic-head">
    <div><div class="eyebrow">Тематический архив ДЗЗ</div><h2 id="thematic-title">Подборки по темам</h2></div>
    <a class="thematic-all" href="../collections/index.html">Все подборки ↗</a>
  </div>
  <div class="thematic-grid">
""" + "\n".join(links) + r"""
  </div>
</section>
"""

def inject_variant_navigation(site_root, rows):
    css = r"""
<style id="thematic-collections-navigation-style">
.thematic-section{position:relative;z-index:1;margin:0 0 68px;padding:24px;border:1px solid var(--line,rgba(157,135,222,.38));border-radius:22px;background:var(--panel,rgba(17,21,45,.85));}
.thematic-head{display:flex;align-items:end;justify-content:space-between;gap:16px;margin:0 0 18px}
.thematic-head h2{font-size:clamp(23px,3vw,30px);font-weight:400;margin:8px 0 0;color:var(--ink,#fff)}
.thematic-all{font:10px Arial,sans-serif;letter-spacing:.1em;color:var(--accent,#c5a5ff);text-decoration:underline;text-underline-offset:4px}
.thematic-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.thematic-button{display:flex;flex-direction:column;gap:10px;min-height:118px;padding:16px;border:1px solid var(--line,rgba(157,135,222,.36));border-radius:17px;background:var(--panel2,rgba(23,27,59,.9));transition:transform .22s,border-color .22s,box-shadow .22s}
.thematic-button:hover{transform:translateY(-3px);border-color:var(--accent,#c5a5ff);box-shadow:0 12px 28px rgba(0,0,0,.22)}
.thematic-button strong{font-size:17px;font-weight:400;line-height:1.22;color:var(--ink,inherit)}
.thematic-number,.thematic-arrow{font:9px Arial,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--muted,#b0afd0)}
.thematic-arrow{margin-top:auto;color:var(--accent,#c5a5ff)}
@media(max-width:850px){.thematic-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.thematic-section{padding:16px;margin-bottom:42px}.thematic-head{align-items:flex-start;flex-direction:column}.thematic-grid{grid-template-columns:1fr}.thematic-button{min-height:90px}}
</style>
"""
    markup = navigation_html(rows)
    for variant in VARIANTS:
        index_path = site_root / variant / "index.html"
        content = index_path.read_text(encoding="utf-8")
        if NAV_MARKER in content:
            continue
        if "</main>" not in content:
            raise SystemExit(f"No </main> in {index_path}")
        content = content.replace("</head>", css + "\n</head>", 1)
        content = content.replace("</main>", markup + "\n</main>", 1)
        index_path.write_text(content, encoding="utf-8")

def render_collection_page(title, slug, rows, is_index=False):
    style = page_styles()
    if is_index:
        cards = []
        groups = defaultdict(list)
        for row in rows:
            groups[row["theme_slug"]].append(row)
        for number, (theme_slug, theme_title) in enumerate(EXPECTED_THEMES.items(), 1):
            count = len(groups[theme_slug])
            cards.append(
                f'<a class="theme-card" href="{esc(theme_slug)}.html">'
                f'<small>{number:02d} · {count} ИЗОБРАЖЕНИЙ</small>'
                f'<strong>{esc(theme_title)}</strong><span class="count">Открыть подборку ↗</span></a>'
            )
        body = r"""
<main class="wrap">
  <div class="breadcrumb"><a href="../cosmic/index.html">Главная</a> / Тематические подборки</div>
  <section class="hero"><div class="eyebrow">Космическая съёмка · 2026</div><h1>Тематические подборки</h1>
  <p class="lead">Отдельные галереи туристических объектов и крупнейших радиотелескопов. Миниатюры размещены в GitHub; нажатие открывает исходный BIG-файл Росcosmos в этой же вкладке.</p></section>
  <div class="theme-grid">
""" + "\n".join(cards) + r"""
  </div>
</main>
"""
        page_title = "Тематические подборки — История в космоснимках"
    else:
        page_rows = rows
        items = []
        for row in page_rows:
            title_text = (row.get("title") or "").strip()
            caption = (row.get("html_caption") or "").strip()
            spacecraft = (row.get("spacecraft") or "").strip()
            visible_title = title_text or caption or f"Снимок {row['image_id']}"
            caption_text = ""
            if caption and caption != title_text:
                caption_text = f'<p>{esc(caption)}</p>'
            meta = []
            if spacecraft:
                meta.append(f'<span>Аппарат: {esc(spacecraft)}</span>')
            meta.append(f'<span>ID: {esc(row["image_id"])}</span>')
            items.append(
                f'<article class="item"><a class="item-image" href="{esc(row["big_source_url"])}" '
                f'aria-label="Открыть оригинал BIG: {esc(visible_title)}">'
                f'<img src="{esc(row["min_raw_url"])}" alt="{esc(visible_title)}" loading="lazy" decoding="async"></a>'
                f'<div class="item-caption"><h2>{esc(visible_title)}</h2>{caption_text}'
                f'<div class="item-meta">{"".join(meta)}<a href="{esc(row["big_source_url"])}">Открыть BIG ↗</a></div></div></article>'
            )
        body = r"""
<main class="wrap">
  <div class="breadcrumb"><a href="../cosmic/index.html">Главная</a> / <a href="index.html">Тематические подборки</a> / """ + esc(title) + r"""</div>
  <section class="hero"><div class="eyebrow">Тематическая коллекция · """ + str(len(page_rows)) + r""" изображений</div><h1>""" + esc(title) + r"""</h1>
  <p class="lead">Миниатюры загружаются из GitHub Raw. При нажатии открывается точный BIG-оригинал из исходного HTML-каталога Роскосмоса.</p>
  <div class="tools"><a class="pill" href="index.html">← Все подборки</a><a class="pill" href="../cosmic/index.html">На главную</a></div></section>
  <section class="gallery">
""" + "\n".join(items) + r"""
  </section>
</main>
"""
        page_title = f"{title} — История в космоснимках"
    return f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(title)} — тематическая подборка спутниковых изображений">
<title>{esc(page_title)}</title>{style}</head><body data-page="thematic-collection">
<header class="top"><div class="wrap topin"><a class="brand" href="../cosmic/index.html">ИСТОРИЯ В КОСМОСНИМКАХ</a>
<nav class="nav"><a href="../cosmic/index.html">Главная</a><a href="index.html">Подборки</a><a href="../cosmic/month-11.html">Календарь</a></nav></div></header>
{body}
<footer class="foot"><div class="wrap">История в космоснимках · тематические коллекции · MIN — GitHub · BIG — исходный архив Роскосмоса</div></footer>
</body></html>
"""

def add_energy_filter(site_root):
    snippets = {}
    for variant in VARIANTS:
        path = site_root / variant / "events-data.js"
        content = path.read_text(encoding="utf-8")
        if ENERGY_MARKER not in content:
            if "window.CALENDAR_EVENTS" not in content:
                raise SystemExit(f"CALENDAR_EVENTS data object not found in {path}")
            code = r"""
/* FULL_SITE_GREEN_ENERGY_FILTER_V1 */
(() => {
  const source = window.CALENDAR_EVENTS || {};
  const filtered = {};
  let excluded = 0;
  const normalize = value => String(value ?? '').toLocaleLowerCase('ru').replace(/[ёЁ]/g, 'е');
  for (const [month, entries] of Object.entries(source)) {
    if (!Array.isArray(entries)) { filtered[month] = entries; continue; }
    filtered[month] = entries.filter(event => {
      const title = normalize(event && (event.title || event.name || ''));
      if (title.includes('зеленая энергетика')) { excluded += 1; return false; }
      return true;
    });
  }
  window.CALENDAR_EVENTS = filtered;
  window.FULL_SITE_EXCLUDED_GREEN_ENERGY_COUNT = excluded;
})();
"""
            content = content.rstrip() + "\n" + code + "\n"
            path.write_text(content, encoding="utf-8")
        else:
            content = content
        snippets[variant] = content
    return snippets

def build_site(rows):
    with tempfile.TemporaryDirectory(prefix="thematic-site-v14-") as temp:
        work = Path(temp) / "site"
        work.mkdir()
        subprocess.run(["tar", "-xJf", str(SOURCE), "-C", str(work)], check=True)
        for required in ("index.html", "cosmic/index.html", "cosmic/events-data.js",
                         "orbital/index.html", "roscosmos/index.html"):
            if not (work / required).is_file():
                raise SystemExit(f"Source archive missing required file: {required}")

        counts = Counter(r["theme_slug"] for r in rows)
        nav_rows = rows
        inject_variant_navigation(work, nav_rows)
        events_filter_content = add_energy_filter(work)
        removed_counts = {}
        for variant, content in events_filter_content.items():
            # The source event data is JavaScript; count all occurrences of the target title
            # before runtime filtering as a static audit. Runtime test is performed in the workflow.
            removed_counts[variant] = len(re.findall(r"зелен[а-яё ]*энергетик", content, re.I))

        collections_dir = work / "collections"
        collections_dir.mkdir(parents=True, exist_ok=True)
        (collections_dir / "index.html").write_text(
            render_collection_page("Тематические подборки", "index", rows, is_index=True),
            encoding="utf-8"
        )
        grouped = defaultdict(list)
        for row in rows:
            grouped[row["theme_slug"]].append(row)
        for slug, title in EXPECTED_THEMES.items():
            page = render_collection_page(title, slug, grouped[slug])
            (collections_dir / f"{slug}.html").write_text(page, encoding="utf-8")

        # Site-local audit report and short source note.
        report = {
            "site_version": "v14",
            "source_archive": "site-source-v13-full.tar.xz",
            "built_at_utc": datetime.now(timezone.utc).isoformat(),
            "thematic_min_total": len(rows),
            "tourism_min": sum(r["collection"] == "tourism" for r in rows),
            "radio_telescope_min": sum(r["collection"] == "radio_telescopes" for r in rows),
            "themes": {EXPECTED_THEMES[k]: counts[k] for k in EXPECTED_THEMES},
            "energy_exclusion": {
                "scope": "full site event-card data only",
                "normalization": "case-insensitive; ё normalized to е",
                "google_calendar_mutated": False,
                "source_calendar_data_mutated": False,
                "runtime_filter_marker": ENERGY_MARKER
            },
            "min_source": "GitHub Raw URLs in assets/thematic_min/manifest.csv",
            "big_source": "Exact Roscosmos BIG URLs extracted from source HTML catalogues",
            "year_event_ids_excluded_from_thematic_pages": ["2249383537", "3859637591"],
            "original_v13_archive_preserved": True,
        }
        (work / "BUILD_REPORT_full_v14.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        with (work / "README.txt").open("a", encoding="utf-8") as stream:
            stream.write(
                "\n\nТЕМАТИЧЕСКИЕ ПОДБОРКИ — FULL V14\n"
                "В главных страницах COSMIC ATLAS, ORBITAL и ROSCOSMOS добавлена навигация по темам.\n"
                "Созданы 9 туристических галерей и отдельная галерея радиотелескопов (40 MIN).\n"
                "MIN загружаются по GitHub Raw URL; нажатие открывает исходный BIG URL Роскосмоса.\n"
                "Из полной версии исключаются календарные карточки с заголовком «Зелёная энергетика».\n"
                "События Google Calendar и исходные календарные данные не изменялись.\n"
            )

        # Fail fast if all ten collection pages and all three entry points are present.
        for slug in EXPECTED_THEMES:
            path = collections_dir / f"{slug}.html"
            if not path.is_file() or "https://raw.githubusercontent.com/neofiter/history_dzz/" not in path.read_text(encoding="utf-8"):
                raise SystemExit(f"Collection page failed URL validation: {slug}")
        for variant in VARIANTS:
            index = (work / variant / "index.html").read_text(encoding="utf-8")
            if NAV_MARKER not in index:
                raise SystemExit(f"Collection navigation not installed in {variant}")
            events = (work / variant / "events-data.js").read_text(encoding="utf-8")
            if ENERGY_MARKER not in events:
                raise SystemExit(f"Energy exclusion filter missing in {variant}")

        # Reproducible archive, preserving the original v13 unchanged.
        subprocess.run([
            "tar", "--sort=name", "--mtime=@0", "--owner=0", "--group=0", "--numeric-owner",
            "-cJf", str(OUTPUT), "-C", str(work), "."
        ], check=True)
        report["collection_pages"] = 10
        report["variant_entry_pages"] = list(VARIANTS)
        report["runtime_energy_filter_injected"] = list(VARIANTS)
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def main():
    if not SOURCE.is_file():
        raise SystemExit(f"Missing original source archive: {SOURCE}")
    if not MANIFEST.is_file():
        raise SystemExit(f"Missing verified thematic MIN manifest: {MANIFEST}")
    rows = read_manifest()
    build_site(rows)
    print(f"Built {OUTPUT.name}: {OUTPUT.stat().st_size} bytes")
    print(f"Validated 239 tourism MIN + 40 radio telescope MIN; generated 10 gallery pages.")
    print("Green-energy exclusion applies only to full-site data copies, not Google Calendar.")
    print("Original site-source-v13-full.tar.xz was left unchanged.")

if __name__ == "__main__":
    main()
