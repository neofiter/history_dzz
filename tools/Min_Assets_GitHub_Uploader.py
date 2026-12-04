#!/usr/bin/env python3
"""Commit DZZ min thumbnails as individual GitHub files. Token is never saved."""
from __future__ import annotations
import base64, csv, getpass, io, json, re, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
import requests

OWNER = "neofiter"
REPO = "history_dzz"
TARGET_BRANCH = "assets/min-thumbnails"
ASSET_DIR = "assets/BIG_min"
IMAGE_RE = re.compile(r"^(?:BIG|min)_(\d{4})_(\d{8})_(\d{10})\.jpg$", re.I)
EXPECTED_IMAGES = 885
API = "https://api.github.com"
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent

class UploadError(RuntimeError):
    pass

def api(method: str, url: str, token: str, payload: dict[str, Any] | None = None, attempts: int = 6) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DZZ-Min-Assets-Uploader",
    }
    for attempt in range(attempts):
        try:
            r = requests.request(method, url, headers=headers, json=payload, timeout=180)
        except requests.RequestException as exc:
            if attempt + 1 == attempts:
                raise UploadError(f"Сетевая ошибка: {exc}") from exc
            time.sleep(min(2 ** attempt, 30))
            continue
        if r.status_code in (403, 429, 500, 502, 503, 504):
            message = r.text[:500]
            if r.status_code == 403 and r.headers.get("X-RateLimit-Remaining") == "0":
                reset = int(r.headers.get("X-RateLimit-Reset", "0") or 0)
                delay = max(5, reset - int(time.time()) + 2)
            else:
                delay = int(r.headers.get("Retry-After", "0") or 0) or min(2 ** attempt, 30)
            if attempt + 1 == attempts:
                raise UploadError(f"GitHub API {r.status_code}: {message}")
            print(f"GitHub временно ограничил запрос ({r.status_code}); повтор через {delay} сек.")
            time.sleep(delay)
            continue
        if not r.ok:
            try:
                detail = r.json().get("message", r.text[:500])
            except Exception:
                detail = r.text[:500]
            raise UploadError(f"GitHub API {r.status_code}: {detail}")
        if r.status_code == 204 or not r.content:
            return {}
        return r.json()
    raise UploadError("Превышено число повторных попыток.")

def read_archive(path: Path):
    if not path.is_file():
        raise UploadError(f"Архив не найден: {path}")
    images = []
    ids = set()
    raw_manifest = None
    with zipfile.ZipFile(path, "r") as z:
        bad = z.testzip()
        if bad:
            raise UploadError(f"Повреждённый элемент архива: {bad}")
        for info in z.infolist():
            if info.is_dir():
                continue
            name = Path(info.filename).name
            if name.lower().endswith(".jpg"):
                m = IMAGE_RE.fullmatch(name)
                if not m:
                    raise UploadError(f"Неподходящее имя JPEG: {name}")
                seq, date, image_id = m.groups()
                if image_id in ids:
                    raise UploadError(f"Повторяется ID снимка: {image_id}")
                ids.add(image_id)
                data = z.read(info)
                if not data:
                    raise UploadError(f"Пустой JPEG: {name}")
                if len(data) > 100 * 1024 * 1024:
                    raise UploadError(f"Файл превышает лимит GitHub 100 MiB: {name}")
                images.append((f"min_{seq}_{date}_{image_id}.jpg", data, date, image_id))
            elif name.lower() in ("min_manifest.csv", "big_min_manifest.csv"):
                raw_manifest = z.read(info)
    images.sort(key=lambda x: x[0])
    if len(images) != EXPECTED_IMAGES:
        raise UploadError(f"Ожидалось {EXPECTED_IMAGES} JPG, найдено {len(images)}.")
    if raw_manifest is None:
        raise UploadError("В архиве отсутствует min_manifest.csv.")
    return images, normalize_manifest(raw_manifest)

def normalize_manifest(raw: bytes) -> bytes:
    rows = list(csv.reader(raw.decode("utf-8-sig").splitlines(), delimiter=";"))
    if not rows:
        raise UploadError("Манифест пуст.")
    for row in rows[1:]:
        if row:
            row[0] = row[0].replace("BIG_", "min_", 1)
        if len(row) > 3:
            row[3] = row[3].replace("BIG_", "min_", 1)
    out = io.StringIO(newline="")
    csv.writer(out, delimiter=";", lineterminator="\n").writerows(rows)
    return ("\ufeff" + out.getvalue()).encode("utf-8")

def make_blob(path: str, data: bytes, token: str):
    body = {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"}
    obj = api("POST", f"{API}/repos/{OWNER}/{REPO}/git/blobs", token, body)
    return path, obj["sha"]

def main() -> int:
    print("Загрузчик миниатюр сайта «История в космоснимках»")
    print(f"Репозиторий: https://github.com/{OWNER}/{REPO}")
    print(f"Целевая ветка: {TARGET_BRANCH}")
    print(f"Папка изображений: {ASSET_DIR}")
    default_zip = APP_DIR / "min_assets_upload.zip"
    entered = input(f"Путь к архиву миниатюр [{default_zip}]: ").strip().strip('"')
    zip_path = Path(entered).expanduser() if entered else default_zip
    if not zip_path.is_absolute():
        zip_path = (Path.cwd() / zip_path).resolve()
    images, manifest = read_archive(zip_path)
    print(f"Архив проверен: {len(images)} JPEG, манифест найден.")
    token = getpass.getpass("GitHub Personal Access Token (ввод скрыт): ").strip()
    if not token:
        raise UploadError("Токен не указан.")
    me = api("GET", f"{API}/user", token)
    repo = api("GET", f"{API}/repos/{OWNER}/{REPO}", token)
    if repo.get("archived"):
        raise UploadError("Репозиторий находится в архиве.")
    if not repo.get("permissions", {}).get("push", False):
        raise UploadError("У токена нет прав записи в репозиторий.")
    base_branch = repo.get("default_branch") or "main"
    base = api("GET", f"{API}/repos/{OWNER}/{REPO}/branches/{base_branch}", token)
    base_sha = base["commit"]["sha"]
    base_commit = api("GET", f"{API}/repos/{OWNER}/{REPO}/git/commits/{base_sha}", token)
    base_tree_sha = base_commit["tree"]["sha"]
    try:
        existing = api("GET", f"{API}/repos/{OWNER}/{REPO}/git/ref/heads/{TARGET_BRANCH}", token)
        if existing.get("object", {}).get("sha"):
            raise UploadError(f"Ветка {TARGET_BRANCH} уже существует. Она не будет перезаписана.")
    except UploadError as exc:
        if "404" not in str(exc) and "Not Found" not in str(exc):
            raise
    state_path = APP_DIR / "min_github_upload_progress.json"
    state = {"base_sha": base_sha, "blobs": {}}
    if state_path.exists():
        try:
            saved = json.loads(state_path.read_text(encoding="utf-8"))
            if saved.get("base_sha") != base_sha:
                raise UploadError("Ветка main изменилась после прерванной загрузки. Удалите файл прогресса для нового запуска.")
            state = saved
        except json.JSONDecodeError as exc:
            raise UploadError("Файл прогресса повреждён; переименуйте или удалите его.") from exc
    blobs = dict(state.get("blobs", {}))
    manifest_path = f"{ASSET_DIR}/min_manifest.csv"
    readme_path = f"{ASSET_DIR}/README.md"
    readme = (
        "# DZZ Cosmik — миниатюры снимков\n\n"
        f"- Количество: {len(images)} JPEG\n"
        "- Имя: min_NNNN_YYYYMMDD_##########.jpg\n"
        "- Последнее поле имени — ID изображения для связи с событием календаря\n"
        f"- Ветка: {TARGET_BRANCH}\n"
        "- Для сайта «История в космоснимках»\n"
    ).encode("utf-8")
    uploads = []
    for name, data, _, _ in images:
        p = f"{ASSET_DIR}/{name}"
        if p not in blobs:
            uploads.append((p, data))
    for p, data in ((manifest_path, manifest), (readme_path, readme)):
        if p not in blobs:
            uploads.append((p, data))
    print(f"Пользователь GitHub: {me.get('login', 'не определён')}")
    print(f"Уже обработано: {len(blobs)}; осталось: {len(uploads)}")
    print("Загрузка бинарных объектов в GitHub началась.")
    done = 0
    failures = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(make_blob, p, data, token): p for p, data in uploads}
        for future in as_completed(futures):
            p = futures[future]
            try:
                path, sha = future.result()
                blobs[path] = sha
                done += 1
                if done % 10 == 0 or done == len(uploads):
                    state["blobs"] = blobs
                    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
                    print(f"Обработано: {done}/{len(uploads)}")
            except Exception as exc:
                failures.append(f"{p}: {exc}")
    state["blobs"] = blobs
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    if failures:
        raise UploadError(f"Ошибок: {len(failures)}. Прогресс сохранён. Первая ошибка: {failures[0]}")
    tree_data = [{"path": p, "mode": "100644", "type": "blob", "sha": sha} for p, sha in sorted(blobs.items())]
    tree = api("POST", f"{API}/repos/{OWNER}/{REPO}/git/trees", token,
               {"base_tree": base_tree_sha, "tree": tree_data})
    commit = api("POST", f"{API}/repos/{OWNER}/{REPO}/git/commits", token,
                 {"message": f"Add {len(images)} min satellite thumbnails for DZZ calendar",
                  "tree": tree["sha"], "parents": [base_sha]})
    api("POST", f"{API}/repos/{OWNER}/{REPO}/git/refs", token,
        {"ref": f"refs/heads/{TARGET_BRANCH}", "sha": commit["sha"]})
    map_path = Path.cwd() / "min_assets_github_map.csv"
    with map_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["filename", "event_date", "image_id", "github_raw_url"])
        for name, _, date, image_id in images:
            url = f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{TARGET_BRANCH}/{ASSET_DIR}/{name}"
            writer.writerow([name, date, image_id, url])
    print("\nЗАГРУЗКА ЗАВЕРШЕНА")
    print(f"Ветка: https://github.com/{OWNER}/{REPO}/tree/{TARGET_BRANCH}/{ASSET_DIR}")
    print(f"Изображений: {len(images)}")
    print(f"Карта ID → URL: {map_path}")
    print("Пример URL:")
    print(f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{TARGET_BRANCH}/{ASSET_DIR}/{images[0][0]}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nОперация прервана. Можно перезапустить: прогресс сохранён.")
        raise SystemExit(130)
    except Exception as exc:
        print(f"\nОШИБКА: {exc}", file=sys.stderr)
        raise SystemExit(2)
