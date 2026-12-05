# -*- coding: utf-8 -*-
"""Thematic MIN/BIG Archive Builder — Windows x64 GUI.

Creates independent MIN and BIG ZIP archives, can generate MIN thumbnails
from BIG (max long edge 800 px, JPEG quality 90), validates ZIP integrity,
and resumes thumbnail creation using a persistent SHA-256 state file.
Original input files are read-only and are never deleted or overwritten.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import queue
import re
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from thematic_big_downloader import download_catalogs

try:
    from PIL import Image, ImageOps
except Exception as exc:  # pragma: no cover - visible message on end-user machine
    Image = None
    ImageOps = None
    _PIL_ERROR = str(exc)
else:
    _PIL_ERROR = ""

APP_VERSION = "1.1.0"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".bmp"}
MAX_EDGE = 800
JPEG_QUALITY = 90


def now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def log_line(log_path: Path, text: str) -> str:
    line = f"{datetime.now().astimezone().isoformat(timespec='seconds')} | {text}"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    return line


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def load_state(path: Path) -> dict:
    if not path.exists():
        return {"version": 1, "generated_min": {}, "archives": {}}
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(obj, dict):
            raise ValueError("State root is not an object")
        obj.setdefault("generated_min", {})
        obj.setdefault("archives", {})
        return obj
    except Exception:
        # Do not silently discard a damaged progress record.
        raise RuntimeError(f"Файл состояния повреждён: {path}. Сохраните его копию и проверьте вручную.")


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, path)


def image_files(folder: Path, exclude_roots: list[Path] | None = None) -> list[Path]:
    excludes = [p.resolve() for p in (exclude_roots or [])]
    result = []
    for p in folder.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            continue
        resolved = p.resolve()
        if any(root == resolved or root in resolved.parents for root in excludes):
            continue
        result.append(p)
    return sorted(result, key=lambda p: str(p.relative_to(folder)).lower())


def min_source_exclude_roots(big_folder: Path, output_root: Path) -> list[Path]:
    """Exclude the output tree only when it is nested inside the BIG source tree.

    The output folder is often the project parent of a BIG subfolder. In that
    layout it must NOT be excluded, otherwise every BIG file is incorrectly
    treated as being inside the output folder and no source images are found.
    """
    big_resolved = big_folder.resolve()
    output_resolved = output_root.resolve()

    if big_resolved == output_resolved:
        raise RuntimeError(
            "Папка сохранения результатов не должна совпадать с исходной папкой BIG. "
            "Выберите отдельную папку для результата."
        )

    try:
        output_resolved.relative_to(big_resolved)
    except ValueError:
        # Output is outside BIG (including its parent or a sibling): it cannot
        # be encountered by BIG.rglob(), so excluding it would hide valid input.
        return []
    return [output_root]


def extract_image_id_date(path: Path) -> tuple[str, str]:
    stem = path.stem
    m = re.search(r"(?:BIG|MIN)[_-]?(\d{4})[_-](\d{8})[_-](\d{10})", stem, re.I)
    if m:
        return m.group(2), m.group(3)
    m = re.search(r"(\d{8})[_-](\d{10})", stem)
    if m:
        return m.group(1), m.group(2)
    ids = re.findall(r"(?<!\d)(\d{10})(?!\d)", stem)
    if ids:
        return "00000000", ids[-1]
    return "00000000", "NOID"


def generated_min_name(index: int, source: Path, used: set[str]) -> str:
    date_part, id_part = extract_image_id_date(source)
    base = f"min_{index:04d}_{date_part}_{id_part}"
    name = base + ".jpg"
    duplicate = 1
    while name.casefold() in used:
        duplicate += 1
        name = f"{base}_dup{duplicate}.jpg"
    used.add(name.casefold())
    return name


def image_dimensions(path: Path) -> tuple[int, int, str]:
    if Image is None:
        return 0, 0, ""
    with Image.open(path) as im:
        return int(im.width), int(im.height), str(im.format or "")


def write_manifest(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, path)


def generate_min_from_big(big_folder: Path, output_root: Path, log_path: Path,
                          state: dict, progress_cb, log_cb) -> tuple[Path, Path, int, int]:
    if Image is None:
        raise RuntimeError("Не найден Pillow. Обратитесь к поставщику EXE или пересоберите программу с Pillow.")
    source_excludes = min_source_exclude_roots(big_folder, output_root)
    generated_folder = output_root / "MIN_generated"
    generated_folder.mkdir(parents=True, exist_ok=True)
    state_path = output_root / ".thematic_archive_state.json"
    files = image_files(big_folder, source_excludes)
    if not files:
        raise RuntimeError(
            f"В папке BIG и её подпапках не найдены изображения поддерживаемых форматов: {big_folder}. "
            "Поддерживаются JPG, JPEG, PNG, TIF, TIFF, WEBP и BMP. "
            "ZIP-архивы сначала нужно распаковать."
        )
    log_cb(f"Поиск BIG завершён: найдено изображений {len(files)}; папка источника: {big_folder}")

    records = state["generated_min"]
    used_names = {Path(v.get("target", "")).name.casefold() for v in records.values() if v.get("status") == "DONE"}
    manifest_rows = []
    done = 0
    errors = 0
    for idx, source in enumerate(files, 1):
        rel = str(source.relative_to(big_folder)).replace("\\", "/")
        source_hash = sha256_file(source)
        prior = records.get(rel, {})
        target_name = prior.get("target_name") or generated_min_name(idx, source, used_names)
        target = generated_folder / target_name
        status = "DONE"
        err = ""
        orig_w = orig_h = out_w = out_h = 0
        try:
            if prior.get("source_sha256") == source_hash and target.exists():
                target_hash = sha256_file(target)
                if target_hash == prior.get("output_sha256"):
                    with Image.open(target) as im:
                        out_w, out_h = im.size
                    orig_w = int(prior.get("source_width", 0))
                    orig_h = int(prior.get("source_height", 0))
                    done += 1
                    manifest_rows.append({
                        "source_relative_path": rel, "source_sha256": source_hash,
                        "source_bytes": source.stat().st_size, "generated_min": target.name,
                        "source_width": orig_w, "source_height": orig_h,
                        "min_width": out_w, "min_height": out_h,
                        "min_bytes": target.stat().st_size, "min_sha256": target_hash,
                        "max_edge_px": MAX_EDGE, "jpeg_quality": JPEG_QUALITY,
                        "status": "SKIPPED_ALREADY_VERIFIED", "note": "Возобновление: файл совпал с контрольной точкой"
                    })
                    log_cb(f"Пропуск, уже проверено: {source.name}")
                    progress_cb(idx, len(files))
                    continue
                raise RuntimeError("MIN-файл существует, но его SHA-256 не совпадает с журналом; перезапись запрещена")
            if target.exists():
                raise RuntimeError("Целевой MIN-файл уже существует вне контрольной точки; перезапись запрещена")

            with Image.open(source) as opened:
                original = ImageOps.exif_transpose(opened)
                orig_w, orig_h = original.size
                im = original.copy()
            im.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
            out_w, out_h = im.size
            if im.mode not in ("RGB", "L"):
                if "A" in im.getbands():
                    rgba = im.convert("RGBA")
                    bg = Image.new("RGB", rgba.size, "white")
                    bg.paste(rgba, mask=rgba.getchannel("A"))
                    im = bg
                else:
                    im = im.convert("RGB")
            elif im.mode == "L":
                im = im.convert("RGB")

            temp_target = target.with_name(target.stem + ".tmp.jpg")
            im.save(temp_target, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
            # Decode the output before committing it to its final name.
            with Image.open(temp_target) as check:
                check.verify()
            os.replace(temp_target, target)
            output_hash = sha256_file(target)
            prior = {
                "source_sha256": source_hash, "target": str(target), "target_name": target.name,
                "output_sha256": output_hash, "source_width": orig_w, "source_height": orig_h,
                "output_width": out_w, "output_height": out_h, "status": "DONE"
            }
            records[rel] = prior
            save_state(state_path, state)
            done += 1
            manifest_rows.append({
                "source_relative_path": rel, "source_sha256": source_hash,
                "source_bytes": source.stat().st_size, "generated_min": target.name,
                "source_width": orig_w, "source_height": orig_h,
                "min_width": out_w, "min_height": out_h,
                "min_bytes": target.stat().st_size, "min_sha256": output_hash,
                "max_edge_px": MAX_EDGE, "jpeg_quality": JPEG_QUALITY,
                "status": "DONE", "note": ""
            })
            log_cb(f"Создан MIN: {target.name} ({out_w}×{out_h})")
        except Exception as exc:
            errors += 1
            status = "ERROR"
            err = str(exc)
            records[rel] = {"source_sha256": source_hash, "target": str(target),
                            "target_name": target.name, "status": "ERROR", "error": err}
            save_state(state_path, state)
            log_cb(f"ОШИБКА {source.name}: {err}")
            manifest_rows.append({
                "source_relative_path": rel, "source_sha256": source_hash,
                "source_bytes": source.stat().st_size, "generated_min": target.name,
                "source_width": orig_w, "source_height": orig_h,
                "min_width": out_w, "min_height": out_h,
                "min_bytes": target.stat().st_size if target.exists() else 0,
                "min_sha256": sha256_file(target) if target.exists() else "",
                "max_edge_px": MAX_EDGE, "jpeg_quality": JPEG_QUALITY,
                "status": status, "note": err
            })
        progress_cb(idx, len(files))

    manifest_path = generated_folder / "MIN_generated_manifest.csv"
    fields = ["source_relative_path", "source_sha256", "source_bytes", "generated_min",
              "source_width", "source_height", "min_width", "min_height", "min_bytes",
              "min_sha256", "max_edge_px", "jpeg_quality", "status", "note"]
    write_manifest(manifest_path, manifest_rows, fields)
    log_cb(f"Генерация MIN закончена: проверено/пропущено {done}, ошибок {errors} из {len(files)}")
    return generated_folder, manifest_path, done, errors


def make_archive(folder: Path, archive_type: str, output_root: Path, log_path: Path,
                 progress_cb, log_cb) -> tuple[Path, str, int, int]:
    if not folder.exists() or not folder.is_dir():
        raise RuntimeError(f"Папка {archive_type} не выбрана или не существует.")
    output_resolved = output_root.resolve()
    folder_resolved = folder.resolve()
    if output_resolved == folder_resolved:
        raise RuntimeError("Папка результата не должна совпадать с исходной папкой; выберите отдельный каталог.")
    output_is_inside_source = folder_resolved in output_resolved.parents
    files = sorted([
        p for p in folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() not in {".zip", ".part"}
        and not (output_is_inside_source and (output_resolved == p.resolve() or output_resolved in p.resolve().parents))
        and not p.name.endswith(".tmp")
    ], key=lambda p: str(p.relative_to(folder)).lower())
    if not files:
        raise RuntimeError(f"В папке {archive_type} нет файлов для архивации.")

    stamp = now_stamp()
    base = f"{archive_type}_archive_{stamp}"
    archive_path = output_root / f"{base}.zip"
    suffix = 1
    while archive_path.exists() or archive_path.with_suffix(".zip.part").exists():
        suffix += 1
        archive_path = output_root / f"{base}_{suffix:02d}.zip"
    temp_path = archive_path.with_suffix(archive_path.suffix + ".part")
    manifest_rows = []
    errors = 0
    output_root.mkdir(parents=True, exist_ok=True)
    log_cb(f"Начато создание {archive_type} ZIP: {len(files)} файлов")
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as zf:
            for idx, path in enumerate(files, 1):
                rel = str(path.relative_to(folder)).replace("\\", "/")
                digest = sha256_file(path)
                w = h = 0
                fmt = ""
                if Image is not None and path.suffix.lower() in IMAGE_EXTS:
                    try:
                        w, h, fmt = image_dimensions(path)
                    except Exception as exc:
                        errors += 1
                        log_cb(f"Предупреждение: изображение не декодируется {rel}: {exc}")
                zf.write(path, arcname=rel)
                manifest_rows.append({
                    "relative_path": rel, "size_bytes": path.stat().st_size,
                    "sha256": digest, "width_px": w, "height_px": h,
                    "format": fmt, "status": "ADDED"
                })
                if idx % 10 == 0 or idx == len(files):
                    log_cb(f"{archive_type}: добавлено {idx}/{len(files)}")
                progress_cb(idx, len(files))
            manifest_fields = ["relative_path", "size_bytes", "sha256", "width_px", "height_px", "format", "status"]
            import io
            text_buffer = io.StringIO(newline="")
            writer = csv.DictWriter(text_buffer, fieldnames=manifest_fields, delimiter=";", lineterminator="\n")
            writer.writeheader()
            writer.writerows(manifest_rows)
            zf.writestr(f"{archive_type}_archive_manifest.csv", "\ufeff" + text_buffer.getvalue())
        with zipfile.ZipFile(temp_path, "r") as verify_zip:
            bad_member = verify_zip.testzip()
            if bad_member:
                raise RuntimeError(f"ZIP integrity test failed at {bad_member}")
            member_count = len(verify_zip.namelist())
        os.replace(temp_path, archive_path)
        archive_sha = sha256_file(archive_path)
        log_cb(f"ZIP test пройден: {member_count} элементов, SHA-256 {archive_sha}")
        return archive_path, archive_sha, len(files), errors
    except Exception:
        # Preserve .part for diagnosis; never touch originals.
        log_cb(f"Архив не завершён; временный файл сохранён: {temp_path}")
        raise


class ArchiveBuilderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"Архиватор тематических подборок MIN / BIG · {APP_VERSION}")
        self.root.geometry("940x700")
        self.root.minsize(820, 620)
        self.events: queue.Queue = queue.Queue()
        self.busy = False
        self.big_var = tk.StringVar()
        self.min_var = tk.StringVar()
        self.out_var = tk.StringVar()
        self.generate_var = tk.BooleanVar(value=True)
        self.use_generated_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Готово к работе")
        self.progress_var = tk.DoubleVar(value=0)
        self._build_ui()
        self.root.after(120, self._poll_events)

    def _build_ui(self):
        pad = {"padx": 8, "pady": 5}
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")
        ttk.Label(top, text="Подготовка ZIP-архивов MIN и BIG", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(top, text="Исходные файлы не изменяются. Повторный запуск продолжает создание MIN по SHA-256.",
                  font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 8))

        box = ttk.LabelFrame(self.root, text="Папки", padding=10)
        box.pack(fill="x", padx=12, pady=4)
        self._folder_row(box, "Исходная папка BIG", self.big_var, self._choose_big)
        self._folder_row(box, "Исходная папка MIN", self.min_var, self._choose_min)
        self._folder_row(box, "Папка сохранения", self.out_var, self._choose_out)

        options = ttk.LabelFrame(self.root, text="Параметры MIN", padding=10)
        options.pack(fill="x", padx=12, pady=6)
        ttk.Checkbutton(options, text="Перед созданием архива сформировать новые MIN из BIG",
                        variable=self.generate_var).pack(anchor="w")
        ttk.Checkbutton(options, text="При архивации MIN использовать сгенерированную папку MIN_generated",
                        variable=self.use_generated_var).pack(anchor="w")
        ttk.Label(options, text="Параметры: JPEG, длинная сторона ≤ 800 px, качество 90, пропорции сохранены.",
                  foreground="#334155").pack(anchor="w", pady=(4, 0))

        actions = ttk.LabelFrame(self.root, text="Операции", padding=10)
        actions.pack(fill="x", padx=12, pady=6)
        row1 = ttk.Frame(actions)
        row1.pack(fill="x")
        ttk.Button(row1, text="1. Создать MIN из BIG", command=self._start_generate).pack(side="left", padx=4, pady=4)
        ttk.Button(row1, text="2. Архив MIN", command=self._start_min_archive).pack(side="left", padx=4, pady=4)
        ttk.Button(row1, text="3. Архив BIG", command=self._start_big_archive).pack(side="left", padx=4, pady=4)
        ttk.Button(row1, text="Создать оба архива", command=self._start_both).pack(side="left", padx=4, pady=4)
        row2 = ttk.Frame(actions)
        row2.pack(fill="x")
        ttk.Button(row2, text="4. Скачать BIG по CSV-каталогам", command=self._start_download_big).pack(side="left", padx=4, pady=4)
        ttk.Label(row2, text="Выберите один или оба CSV; загрузка сохраняется в BIG/ внутри папки результата.", foreground="#475569").pack(side="left", padx=8)

        progress = ttk.Frame(self.root, padding=(12, 4))
        progress.pack(fill="x")
        ttk.Label(progress, textvariable=self.status_var).pack(anchor="w")
        self.progress = ttk.Progressbar(progress, variable=self.progress_var, maximum=100, mode="determinate")
        self.progress.pack(fill="x", pady=5)

        log_frame = ttk.LabelFrame(self.root, text="Журнал операций", padding=8)
        log_frame.pack(fill="both", expand=True, padx=12, pady=6)
        self.log_text = tk.Text(log_frame, height=16, wrap="word", font=("Consolas", 9), state="disabled")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        foot = ttk.Frame(self.root, padding=(12, 0, 12, 10))
        foot.pack(fill="x")
        ttk.Label(foot, text="Лог и файл состояния сохраняются в папке результата. Существующие архивы не перезаписываются.",
                  foreground="#475569").pack(anchor="w")

    def _folder_row(self, parent, label, var, cmd):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=22).pack(side="left")
        ttk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True, padx=5)
        ttk.Button(row, text="Обзор…", command=cmd, width=12).pack(side="left")

    def _choose_big(self):
        p = filedialog.askdirectory(title="Выберите папку с исходными BIG")
        if p: self.big_var.set(p)

    def _choose_min(self):
        p = filedialog.askdirectory(title="Выберите папку с готовыми MIN")
        if p: self.min_var.set(p)

    def _choose_out(self):
        p = filedialog.askdirectory(title="Выберите папку для результатов и архивов")
        if p: self.out_var.set(p)

    def _log(self, text: str):
        self.events.put(("log", text))

    def _progress(self, current: int, total: int):
        self.events.put(("progress", current, total))

    def _start_worker(self, fn):
        if self.busy:
            messagebox.showinfo("Операция выполняется", "Дождитесь окончания текущей операции.")
            return
        self.busy = True
        self.progress_var.set(0)
        self.status_var.set("Операция выполняется…")
        threading.Thread(target=self._worker_wrapper, args=(fn,), daemon=True).start()

    def _worker_wrapper(self, fn):
        try:
            fn()
            self.events.put(("done", "Операция завершена."))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _paths(self):
        big = Path(self.big_var.get()).expanduser() if self.big_var.get().strip() else None
        min_dir = Path(self.min_var.get()).expanduser() if self.min_var.get().strip() else None
        output = Path(self.out_var.get()).expanduser() if self.out_var.get().strip() else None
        if output is None:
            raise RuntimeError("Выберите папку сохранения результатов.")
        output.mkdir(parents=True, exist_ok=True)
        return big, min_dir, output

    def _log_context(self, output: Path):
        log_path = output / "thematic_archive_builder.log"
        state_path = output / ".thematic_archive_state.json"
        state = load_state(state_path)
        return log_path, state_path, state

    def _start_generate(self):
        def task():
            big, _, output = self._paths()
            if big is None or not big.exists():
                raise RuntimeError("Выберите существующую папку BIG.")
            log_path, state_path, state = self._log_context(output)
            self._log(log_line(log_path, "Запуск генерации MIN из BIG"))
            folder, manifest, done, errors = generate_min_from_big(
                big, output, log_path, state, self._progress,
                lambda msg: self._log(log_line(log_path, msg)))
            self._log(log_line(log_path, f"MIN folder: {folder}; manifest: {manifest}; verified: {done}; errors: {errors}"))
            if errors:
                raise RuntimeError(f"Генерация завершена с ошибками: {errors}. Подробности — в журнале.")
        self._start_worker(task)

    def _start_download_big(self):
        catalogs = filedialog.askopenfilenames(
            title="Выберите CSV-каталоги с BIG URL (можно выбрать оба)",
            filetypes=[("CSV каталоги", "*.csv"), ("Все файлы", "*.*")]
        )
        if not catalogs:
            return
        if not self.out_var.get().strip():
            chosen = filedialog.askdirectory(title="Выберите папку для загружаемых BIG и отчётов")
            if not chosen:
                return
            self.out_var.set(chosen)

        def task():
            _, _, output = self._paths()
            log_path, _, _ = self._log_context(output)
            self._log(log_line(log_path, f"Начата загрузка BIG по CSV: {len(catalogs)} каталог(ов)"))
            result = download_catalogs(
                [Path(p) for p in catalogs], output,
                progress_cb=self._progress,
                log_cb=lambda msg: self._log(log_line(log_path, msg)),
                workers=4, retries=3, timeout=60
            )
            summary = result["summary"]
            self._log(log_line(log_path, f"BIG download summary: {json.dumps(summary, ensure_ascii=False)}"))
            self._log(log_line(log_path, f"BIG folder: {result['big_folder']}; manifest: {result['manifest']}"))
            if summary.get("ERROR", 0) or summary.get("CONFLICT_NOT_OVERWRITTEN", 0):
                raise RuntimeError(f"Загрузка завершена с ошибками/конфликтами: {summary}. Проверьте BIG_download_manifest.csv.")
        self._start_worker(task)

    def _start_min_archive(self):
        def task():
            _, min_dir, output = self._paths()
            if self.generate_var.get() and self.use_generated_var.get():
                min_dir = output / "MIN_generated"
            if min_dir is None or not min_dir.exists():
                raise RuntimeError("Выберите папку MIN или сначала сгенерируйте MIN из BIG.")
            log_path, _, _ = self._log_context(output)
            self._log(log_line(log_path, "Запуск архивации MIN"))
            path, digest, count, errs = make_archive(min_dir, "MIN", output, log_path,
                                                     self._progress, lambda msg: self._log(log_line(log_path, msg)))
            self._log(log_line(log_path, f"Создан {path.name}; файлов: {count}; ошибки декодирования: {errs}; SHA-256: {digest}"))
        self._start_worker(task)

    def _start_big_archive(self):
        def task():
            big, _, output = self._paths()
            if big is None or not big.exists():
                raise RuntimeError("Выберите существующую папку BIG.")
            log_path, _, _ = self._log_context(output)
            self._log(log_line(log_path, "Запуск архивации BIG"))
            path, digest, count, errs = make_archive(big, "BIG", output, log_path,
                                                     self._progress, lambda msg: self._log(log_line(log_path, msg)))
            self._log(log_line(log_path, f"Создан {path.name}; файлов: {count}; ошибки декодирования: {errs}; SHA-256: {digest}"))
        self._start_worker(task)

    def _start_both(self):
        def task():
            big, min_dir, output = self._paths()
            if big is None or not big.exists():
                raise RuntimeError("Выберите существующую папку BIG.")
            log_path, state_path, state = self._log_context(output)
            if self.generate_var.get():
                self._log(log_line(log_path, "Перед архивацией запускается генерация MIN из BIG"))
                min_dir, manifest, done, errors = generate_min_from_big(
                    big, output, log_path, state, self._progress,
                    lambda msg: self._log(log_line(log_path, msg)))
                if errors:
                    raise RuntimeError(f"MIN не готов: обнаружено ошибок {errors}; архивы не запускаются.")
            elif not (min_dir and min_dir.exists()):
                raise RuntimeError("Укажите папку MIN или включите генерацию MIN из BIG.")
            self._log(log_line(log_path, "Запуск создания MIN и BIG ZIP"))
            min_path, min_hash, min_count, min_err = make_archive(min_dir, "MIN", output, log_path,
                                                                   self._progress, lambda msg: self._log(log_line(log_path, msg)))
            big_path, big_hash, big_count, big_err = make_archive(big, "BIG", output, log_path,
                                                                   self._progress, lambda msg: self._log(log_line(log_path, msg)))
            self._log(log_line(log_path, f"ИТОГ MIN: {min_path.name}; {min_count} файлов; SHA-256 {min_hash}"))
            self._log(log_line(log_path, f"ИТОГ BIG: {big_path.name}; {big_count} файлов; SHA-256 {big_hash}"))
        self._start_worker(task)

    def _poll_events(self):
        try:
            while True:
                item = self.events.get_nowait()
                if item[0] == "log":
                    self.log_text.configure(state="normal")
                    self.log_text.insert("end", item[1] + "\n")
                    self.log_text.see("end")
                    self.log_text.configure(state="disabled")
                elif item[0] == "progress":
                    current, total = item[1], item[2]
                    self.progress_var.set(100 * current / max(total, 1))
                    self.status_var.set(f"Обработано {current} из {total}")
                elif item[0] == "done":
                    self.busy = False
                    self.status_var.set(item[1])
                    self.progress_var.set(100)
                elif item[0] == "error":
                    self.busy = False
                    self.status_var.set("Операция завершилась с ошибкой")
                    self.log_text.configure(state="normal")
                    self.log_text.insert("end", "ОШИБКА: " + item[1] + "\n")
                    self.log_text.see("end")
                    self.log_text.configure(state="disabled")
                    messagebox.showerror("Ошибка", item[1])
        except queue.Empty:
            pass
        self.root.after(120, self._poll_events)


def main():
    if Image is None:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Не удалось запустить", f"Pillow недоступен: {_PIL_ERROR}")
        return
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    ArchiveBuilderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
