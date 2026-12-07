# Экстренное восстановление — v16 COSMIC

## Контрольная точка
- Repo: `neofiter/history_dzz`
- База: `release/site-v15-next-iteration` / `9bb17515310e0057f355e02a481db56447b1c35a`
- Рабочая ветка: `work/site-v16-clean-iteration`
- Последний известный commit ветки: `31428ee8cc89f4cf357689c5e1bf950b2a765fdb`
- Commit каталожных перемещений: `6d9d8c28d9f2bb6b20cc523089d4993ed883bd30`
- Commit манифеста: `31428ee8cc89f4cf357689c5e1bf950b2a765fdb`
- HTML-пакет: `SITE_V16_CLEAN_ITERATION_2026-12-08.zip`; его файлы HTML/CSS/JS не закоммичены в рабочую ветку.
- `main` / GitHub Pages не менялись.

## Продолжить
1. Открыть ветку `work/site-v16-clean-iteration` и сверить последний commit с этим файлом и `SITE_V16_STOP_STATE.json`.
2. Базовые файлы взять из `release/site-v15-next-iteration` или recovery ZIP; реестр — `BIG_extraction_register (1).xlsx`; нормализованные данные — `event-card-metadata-v16.csv`.
3. Сборка:
```bash
python tools/build_site_v16.py --source source/site-v15-source --out site-v16 --metadata-csv source/event-card-metadata-v16.csv --asset-ref 6d9d8c28d9f2bb0d5f00802ced4bc2d3202f2250
```
4. Проверить локальный QA и контрольные суммы; в расширенном QA использовать актуальный клон репозитория и `tools/qa_site_v16.py`.
5. Публикацию выполнять только после отдельного решения.

## Откат
- Полный возврат: взять неизменённую ветку `release/site-v15-next-iteration`, не переписывая историю.
- Отмена только изменений каталогов: сначала `git revert 31428ee8cc89f4cf357689c5e1bf950b2a765fdb`, затем `git revert 6d9d8c28d9f2bb6b20cc523089d4993ed883bd30`, предварительно убедившись, что позже не добавлены зависимые коммиты.
- Для сломанного локального результата — повторить сборку из исходного v15 и приложенного реестра. Не использовать `reset --hard`, не удалять историю, не менять `main`.

## Проверить после восстановления
- 885 MIN JPEG, 36 Telegram BIG JPEG, 279 тематических MIN в GitHub; старые каталоги объединённых тематик отсутствуют.
- 24 HTML, 2 JS, 24 inline scripts, 279 тематических карточек, 910 карточек событий; QA errors=0.
- Только COSMIC; нет Cloudinary; обычные BIG Роскосмоса не переписаны.
- Логотипы Роскосмоса, РКС и НЦ ОМЗ остаются открытой задачей: нужны актуальные оригиналы высокого разрешения.
