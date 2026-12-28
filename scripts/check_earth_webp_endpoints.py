#!/usr/bin/env python3
"""Verify every full-size and responsive Earth WebP endpoint before Pages deploy."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://history-dzz-independent-loader.neofiter.workers.dev/earth/"
FRAMES = [f"{hour:02d}{minute:02d}" for hour in range(24) for minute in (0, 30)]
WIDTHS = ("512", "1024", "1600", "2000")


def check(url: str) -> tuple[str, str]:
    request = Request(url, method="HEAD", headers={"User-Agent": "history-dzz-pages-webp-check"})
    try:
        with urlopen(request, timeout=30) as response:
            status = response.status
            headers = response.headers
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"{url}: request failed: {exc}") from exc

    content_type = headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    length = headers.get("Content-Length")
    cache = headers.get("Cache-Control", "").lower()
    if status != 200:
        raise RuntimeError(f"{url}: HTTP {status}")
    if content_type != "image/webp":
        raise RuntimeError(f"{url}: expected image/webp, received {content_type!r}")
    if not length or int(length) <= 0:
        raise RuntimeError(f"{url}: missing/empty Content-Length")
    if "immutable" not in cache:
        raise RuntimeError(f"{url}: expected immutable cache headers, received {cache!r}")
    if not headers.get("ETag"):
        raise RuntimeError(f"{url}: missing ETag")
    return url, length


def check_png_endpoint_disabled() -> None:
    url = BASE + "frame/1430.png"
    request = Request(url, method="HEAD", headers={"User-Agent": "history-dzz-pages-webp-check"})
    try:
        with urlopen(request, timeout=30) as response:
            raise RuntimeError(f"Legacy PNG Earth endpoint must be disabled; received HTTP {response.status}")
    except HTTPError as exc:
        if exc.code != 404:
            raise RuntimeError(f"Legacy PNG Earth endpoint returned unexpected HTTP {exc.code}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not verify disabled PNG Earth endpoint: {exc}") from exc
    print("Verified legacy Earth PNG endpoint is disabled (HTTP 404).")


def main() -> None:
    check_png_endpoint_disabled()
    urls = []
    for frame in FRAMES:
        for width in WIDTHS:
            if width == "2000":
                urls.append(BASE + "full-webp/" + frame + ".webp")
            else:
                urls.append(BASE + "variant/" + frame + "/" + width + ".webp")

    failures = []
    total_bytes = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        future_map = {pool.submit(check, url): url for url in urls}
        for future in as_completed(future_map):
            url = future_map[future]
            try:
                _, length = future.result()
                total_bytes += int(length)
            except Exception as exc:
                failures.append(str(exc))
                print("ERROR", exc)

    if failures:
        raise SystemExit(f"{len(failures)} of {len(urls)} WebP endpoints failed")

    print(
        f"Verified {len(FRAMES)} frames with {len(WIDTHS)} adaptive WebP candidates "
        f"(512/1024/1600/2000 px); {len(urls)} endpoints total, "
        f"{total_bytes:,} bytes in HEAD metadata."
    )


if __name__ == "__main__":
    main()
