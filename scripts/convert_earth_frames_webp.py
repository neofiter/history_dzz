#!/usr/bin/env python3
"""Create full-resolution WebP copies of the 48 original Earth frames in R2; handles split ZIP entries."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json
import time

BASE = "https://history-dzz-independent-loader.neofiter.workers.dev/earth/convert-webp/"
FRAMES = [f"{hour:02d}{minute:02d}" for hour in range(24) for minute in (0, 30)]


def convert(frame: str) -> dict:
    url = BASE + frame
    request = Request(
        url,
        data=b"",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/octet-stream",
            "User-Agent": "history-dzz-earth-webp-migration",
        },
        method="POST",
    )
    last_error = None
    for attempt in range(1, 4):
        try:
            with urlopen(request, timeout=90) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if not payload.get("ok"):
                raise RuntimeError(f"{frame}: {payload}")
            if payload.get("contentType") != "image/webp":
                raise RuntimeError(f"{frame}: unexpected content type: {payload}")
            if payload.get("width") not in (None, 2000) or payload.get("height") not in (None, 2000):
                raise RuntimeError(f"{frame}: unexpected source dimensions: {payload}")
            return payload
        except HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", errors="replace")
            except Exception:
                detail = ""
            last_error = RuntimeError(f"HTTP {exc.code}: {detail or exc.reason}")
            if attempt < 3:
                time.sleep(attempt * 2)
        except (URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(attempt * 2)
    raise RuntimeError(f"Conversion failed for {frame}: {last_error}")


def main() -> None:
    results = []
    failures = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        future_map = {pool.submit(convert, frame): frame for frame in FRAMES}
        for future in as_completed(future_map):
            frame = future_map[future]
            try:
                result = future.result()
                results.append(result)
                source = result.get("sourceBytes")
                output = result.get("outputBytes", result.get("size"))
                saved = result.get("savedPercent")
                print(
                    f"OK {frame}: {result.get('key')} "
                    f"{source or '-'} -> {output} bytes "
                    f"saved={saved if saved is not None else 'existing'}%"
                )
            except Exception as exc:
                failures.append((frame, str(exc)))
                print(f"ERROR {frame}: {exc}")

    print(f"\nConverted/verified: {len(results)} of {len(FRAMES)}")
    if failures:
        for frame, error in failures:
            print(f"FAILED {frame}: {error}")
        raise SystemExit(1)
    if len(results) != 48:
        raise SystemExit(f"Expected 48 frames, received {len(results)}")

    new_objects = [x for x in results if not x.get("exists")]
    total_original = sum(x.get("sourceBytes", 0) for x in new_objects)
    total_webp = sum(x.get("outputBytes", 0) for x in new_objects)
    print(f"New WebP objects: {len(new_objects)}")
    print(f"Original bytes: {total_original}")
    print(f"WebP bytes: {total_webp}")
    if total_original:
        print(f"Aggregate size reduction: {(1-total_webp/total_original)*100:.1f}%")


if __name__ == "__main__":
    main()
