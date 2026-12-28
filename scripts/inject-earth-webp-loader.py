#!/usr/bin/env python3
"""Overlay the canonical WebP-only Earth loader into the Pages build."""
from pathlib import Path
import re
import shutil
import sys

SITE_VERSION_QUERY = "v=18.1-earth-webp-2000"
EXPECTED_PAGES = 25


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: inject-earth-webp-loader.py SITE_ROOT")

    site_root = Path(sys.argv[1]).resolve()
    repo_root = Path.cwd()
    canonical = repo_root / "cosmic/assets/js/earth-half-hour-clock.js"
    game_loader = repo_root / "game/assets/js/earth-half-hour-clock.js"

    if not canonical.is_file() or not game_loader.is_file():
        raise SystemExit("Canonical Earth loader source files are missing")

    loader_text = canonical.read_text(encoding="utf-8")
    game_loader_text = game_loader.read_text(encoding="utf-8")
    if game_loader_text != loader_text:
        raise SystemExit("Site and game Earth loader sources must be identical")
    if ".png" in loader_text.lower() or "FRAME_BASE" in loader_text:
        raise SystemExit("Earth loader must not contain a PNG fallback")
    if "FULL_WEBP_BASE" not in loader_text or "/earth/variant/" not in loader_text:
        raise SystemExit("Earth loader is missing the full-size or responsive WebP route")
    if "2000w" not in loader_text:
        raise SystemExit("Earth loader must include the 2000px full-resolution WebP in srcset")

    targets = [
        site_root / "cosmic/assets/js/earth-half-hour-clock.js",
        site_root / "game/assets/js/earth-half-hour-clock.js",
    ]
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(canonical, target)

    ref_pattern = re.compile(
        r"""(?P<prefix>src=(?P<quote>["'])(?P<url>[^"']*earth-half-hour-clock\.js))"""
        r"""(?:\?[^"']*)?(?P=quote)""",
        re.IGNORECASE,
    )

    html_files = sorted(site_root.rglob("*.html"))
    changed_pages = 0
    references = 0
    for page in html_files:
        original = page.read_text(encoding="utf-8")
        count = len(ref_pattern.findall(original))
        if not count:
            continue
        references += count
        updated, substitutions = ref_pattern.subn(
            lambda match: match.group("prefix") + "?" + SITE_VERSION_QUERY + match.group("quote"),
            original,
        )
        if substitutions:
            page.write_text(updated, encoding="utf-8")
            changed_pages += 1

    if references != EXPECTED_PAGES:
        raise SystemExit(
            f"Expected {EXPECTED_PAGES} Earth-loader references, found {references}"
        )

    for page in html_files:
        text = page.read_text(encoding="utf-8")
        if "earth-half-hour-clock.js" in text and SITE_VERSION_QUERY not in text:
            raise SystemExit(f"Unversioned Earth loader reference remains: {page}")

    print(
        f"Installed WebP-only Earth loader in {len(targets)} assets; "
        f"updated {references} references across {changed_pages} HTML pages."
    )


if __name__ == "__main__":
    main()
