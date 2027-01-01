#!/usr/bin/env python3
"""Make the published historical-event calendar follow the current Moscow calendar year."""
from __future__ import annotations

import re
import sys
from pathlib import Path

YEAR_ADAPTER = r'''<script data-dzz-calendar-year-adapter="v1">
(() => {
  'use strict';
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: 'Europe/Moscow',
    year: 'numeric'
  }).formatToParts(new Date());
  const yearPart = parts.find(part => part.type === 'year');
  const year = Number(yearPart && yearPart.value) || new Date().getFullYear();
  window.DZZ_CALENDAR_YEAR = year;

  // Event records are annual calendar entries. Their stored 2026 prefix is a
  // dataset anchor, not the historical year stated in each event title.
  let rebasedCount = 0;
  Object.values(window.CALENDAR_EVENTS || {}).forEach(entries => {
    if (!Array.isArray(entries)) return;
    entries.forEach(event => {
      if (!event || typeof event.date !== 'string') return;
      const match = /^\d{4}-(\d{2})-(\d{2})$/.exec(event.date);
      if (!match) return;
      const month = Number(match[1]);
      const day = Number(match[2]);
      const check = new Date(Date.UTC(year, month - 1, day));
      if (
        check.getUTCFullYear() !== year ||
        check.getUTCMonth() !== month - 1 ||
        check.getUTCDate() !== day
      ) return;
      event.date = String(year) + '-' + match[1] + '-' + match[2];
      rebasedCount += 1;
    });
  });
  window.DZZ_CALENDAR_REBASED_EVENT_COUNT = rebasedCount;

  const replaceYear = value => String(value || '').replace(/\b2026\b/g, String(year));
  document.title = replaceYear(document.title);
  document.querySelectorAll('meta[name="description"]').forEach(meta => {
    meta.content = replaceYear(meta.content);
  });

  // Preserve nested month-name elements while refreshing visible year labels.
  document.querySelectorAll(
    '.sectionhead h2, .breadcrumb, .monthhero .eyebrow, .monthhero h1, .calhead strong'
  ).forEach(element => {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) node.nodeValue = replaceYear(node.nodeValue);
  });

  document.documentElement.dataset.calendarYear = String(year);
})();
</script>'''

COLLECTION_NAV_SCRIPT = r'''<script data-dzz-current-calendar-month="v1">
(() => {
  const values = new Intl.DateTimeFormat('en-US', {
    timeZone: 'Europe/Moscow', month: '2-digit'
  }).formatToParts(new Date());
  const monthPart = values.find(part => part.type === 'month');
  const month = Number(monthPart && monthPart.value) || new Date().getMonth() + 1;
  const href = '../cosmic/month-' + String(month).padStart(2, '0') + '.html';
  document.querySelectorAll('[data-current-calendar-link]').forEach(link => {
    link.setAttribute('href', href);
  });
})();
</script>'''

def fail(message: str) -> None:
    raise SystemExit(f"Calendar-year adaptation failed: {message}")

def patch_cosmic(site_root: Path) -> int:
    cosmic = site_root / "cosmic"
    data_file = cosmic / "events-data.js"
    if not data_file.is_file():
        fail("cosmic/events-data.js is missing from the site archive")

    month_pages = sorted(cosmic.glob("month-*.html"))
    expected_month_names = {f"month-{month:02d}.html" for month in range(1, 13)}
    actual_month_names = {page.name for page in month_pages}
    if actual_month_names != expected_month_names:
        fail(f"expected all 12 month pages; found {sorted(actual_month_names)}")

    html_pages = sorted(cosmic.glob("*.html"))
    patched_pages = 0
    data_tag_re = re.compile(
        r"""(<script\b(?=[^>]*\bsrc\s*=\s*["'][^"']*(?:/)?events-data\.js(?:\?[^"']*)?["'])[^>]*>\s*</script>)""",
        re.IGNORECASE
    )

    for page in html_pages:
        try:
            html = page.read_bytes().decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            fail(f"non-UTF-8 HTML in {page.relative_to(site_root)}: {exc}")

        # Build every calendar grid against the real current year.
        html, year_count = re.subn(
            r'\bconst\s+year\s*=\s*2026\s*;',
            'const year = Number(window.DZZ_CALENDAR_YEAR) || new Date().getFullYear();',
            html
        )
        if page.name.startswith("month-") and year_count != 1:
            fail(f"expected one calendar year constant in {page.relative_to(site_root)}; found {year_count}")

        # These templates render after the adapter; replace their year token
        # without touching historical years in event titles or stable event IDs.
        dollar = chr(36)
        html = html.replace(dollar + '{m.toLowerCase()} 2026', dollar + '{m.toLowerCase()} ' + dollar + '{year}')
        html = html.replace('title="' + dollar + '{m} 2026"', 'title="' + dollar + '{m} ' + dollar + '{year}"')
        html = html.replace('} / 2026</span>', '} / ' + dollar + '{year}</span>')
        html = html.replace(dollar + '{MONTHS_GENITIVE[month-1]} 2026', dollar + '{MONTHS_GENITIVE[month-1]} ' + dollar + '{year}')

        # Put the adapter after the dataset and before the inline page script.
        html = re.sub(
            r"""<script\s+data-dzz-calendar-year-adapter=["']v1["']>.*?</script\s*>\s*""",
            '',
            html,
            flags=re.IGNORECASE | re.DOTALL
        )
        html, inserted = data_tag_re.subn(
            lambda match: match.group(1) + '\n' + YEAR_ADAPTER + '\n',
            html,
            count=1
        )
        has_calendar_data = bool(re.search(r'events-data\.js', html, re.IGNORECASE))
        if has_calendar_data and inserted != 1:
            fail(f"could not place year adapter after events-data.js in {page.relative_to(site_root)}")
        if page.name.startswith("month-") and not has_calendar_data:
            fail(f"month page does not load events-data.js: {page.relative_to(site_root)}")

        if (page.name.startswith("month-") or page.name == "index.html") and 'data-dzz-calendar-year-adapter="v1"' not in html:
            fail(f"calendar year adapter missing from {page.relative_to(site_root)}")
        if page.name.startswith("month-") and re.search(r'\bconst\s+year\s*=\s*2026\s*;', html):
            fail(f"hard-coded calendar year remains in {page.relative_to(site_root)}")

        page.write_text(html, encoding="utf-8", newline="")
        patched_pages += 1

    return patched_pages

def patch_collection_nav(site_root: Path) -> int:
    collections = site_root / "collections"
    if not collections.is_dir():
        return 0
    pages = sorted(collections.glob("*.html"))
    patched = 0
    for page in pages:
        html = page.read_bytes().decode("utf-8", errors="strict")
        html = re.sub(
            r"""<script\s+data-dzz-current-calendar-month=["']v1["']>.*?</script\s*>\s*""",
            '',
            html,
            flags=re.IGNORECASE | re.DOTALL
        )
        if not re.search(r'data-current-calendar-link', html):
            continue
        html, count = re.subn(r'</body\s*>', COLLECTION_NAV_SCRIPT + '\n</body>', html, count=1, flags=re.IGNORECASE)
        if count != 1:
            fail(f"could not update current-month navigation in {page.relative_to(site_root)}")
        page.write_text(html, encoding="utf-8", newline="")
        patched += 1
    return patched

def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: inject-calendar-year.py <pages-build-directory>")
    site_root = Path(sys.argv[1]).resolve()
    if not site_root.is_dir():
        fail(f"build directory does not exist: {site_root}")
    page_count = patch_cosmic(site_root)
    collection_count = patch_collection_nav(site_root)
    print(
        f"Calendar-year adaptation installed on {page_count} COSMIC HTML pages "
        f"and current-month navigation on {collection_count} collection pages. "
        "Runtime year is Europe/Moscow; annual event dates, month lengths, "
        "weekday offsets and leap years follow that calendar."
    )

if __name__ == "__main__":
    main()
