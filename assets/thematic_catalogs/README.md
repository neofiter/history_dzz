# Тематические каталоги MIN/BIG — полная выборка HTML

Рабочая редакция от 4 декабря 2026 года. Источник: `Разделы.rar`, распакованный полностью; использованы три полных HTML-файла и вложенные ресурсы. MHT не нужен.

## Включённые разделы

- `radio_telescopes_catalog.csv` — 40 изображений раздела «Крупнейшие радиотелескопы мира»: 20 изображений с названием объекта и 20 изображений с общей подписью спутника.
- `tourist_beauties_russia_catalog.csv` — 325 изображений раздела «Туристические красоты России»: 255 изображений с названием объекта и 70 изображений с общей подписью спутника.
- Для всех 365 строк BIG URL извлечён из HTML, а не сгенерирован из названия объекта.

## Поля и достоверность

В каждом CSV есть отдельная колонка `image_caption` — подпись, которая будет оптически извлечена из BIG. `html_caption` хранит подпись, извлечённую из HTML, отдельно от OCR. `spacecraft` — исходная подпись спутника из HTML.

Для туристического каталога 45 MIN URL восстановлены из ранее аудированной пары MIN/BIG по совпадающему 10-значному ID. Ещё 280 MIN URL остаются кандидатами, построенными по шаблону Roscosmos `/cache/gallery/min/{gallery_id}/{image_id}.jpg`; они помечены `PATTERN_DERIVED_UNVERIFIED` и не должны считаться проверенными. Один ранее аудированный объект — озеро Кезенойам, ID `6189157872` — в полной HTML-выборке этого раздела отсутствует.

Для радиотелескопов все 40 MIN URL пока являются кандидатами по шаблону и требуют проверки. `big_source_url` во всех 365 строках — точный BIG URL из HTML. Локальные `archive_preview_asset` — встроенные preview 800×450; они не считаются настоящими MIN.

`min_generated_filename` — целевое имя будущего MIN. Если исходный HTML не содержит даты, в имени используется временный маркер `00000000`, а не выдуманная дата. GitHub Raw URL оставлены пустыми до фактической загрузки файлов.

## Продолжение

- Dropbox Paper: [Журнал тематических подборок MIN/BIG](https://www.dropbox.com/scl/fi/yg84c1kbwslfeu9b9dsdv/MIN_BIG-2.paper?rlkey=vvrd7dim9wipyvke5bplhvd3h&dl=0)
- Windows x64 EXE build: [GitHub Actions run 47424359119](https://github.com/neofiter/history_dzz/actions/runs/47424359119). Artifact retention до 2027-01-03.
- Google Calendar не используется.
- Каталоги находятся в рабочей ветке `work/thematic-collections`; `main`, сайт и GitHub Pages не затронуты.


## Скачивание BIG

Функция загрузки BIG входит в версию 1.1 архиватора. В Windows GUI нажмите «4. Скачать BIG по CSV-каталогам», выберите один или оба CSV и укажите папку результата. BIG сохраняются в BIG/<collection_id>/; имя содержит порядковый номер и 10-значный ID.

Загрузчик:
- читает только точные адреса из big_source_url, извлечённые из HTML;
- использует до 4 параллельных потоков и до 4 повторов запросов;
- проверяет HTTP-ответ и декодирование JPEG, вычисляет SHA-256;
- сохраняет исходные CSV без изменений и формирует отдельные *_BIG_download_report.csv и BIG_download_manifest.csv;
- после прерывания пропускает существующие корректные JPEG; конфликтующий файл не перезаписывает;
- ведёт локальный файл состояния .big_download_state.json.

CLI-вариант из корня репозитория:

python tools/thematic_big_downloader.py assets/thematic_catalogs/radio_telescopes_catalog.csv assets/thematic_catalogs/tourist_beauties_russia_catalog.csv --output downloads --workers 4 --retries 4 --timeout 90

GitHub Actions workflow Build thematic MIN BIG archive EXE также скачивает BIG из обоих каталогов и загружает отдельный artifact thematic_BIG_downloads вместе с отчётами. Артефакты Actions доступны 30 дней.
