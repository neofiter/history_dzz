# Отказ от Cloudflare R2 для изображений Земли — 31.12.2026

## Состояние сайта
- Интеграция изображений Земли через Cloudflare R2 отменена.
- Главный сайт собирается из проверенного архива `release-inbox/v17.9/site-source-v17.9-review.tar.xz`; этап инъекции R2-загрузчика и проверка R2-endpoints удалены из Pages workflow.
- Изображения Земли снова загружаются с прежнего публичного GitHub-источника:
  `https://raw.githubusercontent.com/neofiter/history_dzz/release/site-v16.5-earth-half-hourly/assets/earth/half-hour/HHMM.png`.
- На игровой странице сохранена версия игры 18.0.3.9, а загрузчик кадров Земли возвращён к v17.3 и прежнему источнику.
- Единая иконка сайта для игровой страницы сохранена.

## Что сохранено без изменений
- Серверные достижения игры через Cloudflare Worker и Cloudflare D1 остаются включёнными.
- `game/app.js`, `game/ACHIEVEMENTS_API.md`, `.github/workflows/game-achievements-sync.yml` и текущий файл `game/achievements/achievements.json` не изменялись.
- Синхронизация зеркала достижений GitHub из Cloudflare D1 продолжает работать.

## Границы отката
Изображения и R2 Worker в Cloudflare не удалялись и не изменялись. Сайт больше не обращается к R2 для изображений Земли; оставленные в хранилище файлы не участвуют в публикации сайта.
