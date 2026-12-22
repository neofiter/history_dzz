# УСТАРЕЛО — НЕ ИСПОЛЬЗОВАТЬ ДЛЯ ПУБЛИКАЦИИ

Этот подготовительный вариант был привязан к исторической ветке игры `release/v18.0.2` и неверно обозначен как версия сайта `18.0.2`. Он заменён корректной подготовкой на основе последнего успешного GitHub Pages-развёртывания от 18 декабря 2026 года:
- сайт: исходник v17.9;
- встроенная игра: 18.0.3.8;
- правильная рабочая ветка: `work/earth-r2-prep-live-v17.9-game-18.0.3.8`.

Новый отчёт: `EARTH_R2_PREPARATION_REPORT_v17.9_game_18.0.3.8.md` в актуальной рабочей ветке.

Не публиковать архивы/сборки этой старой ветки. Production и `main` не менялись.

---

# Earth / Cloudflare R2 — staging preparation

- Base site archive: Box file 2661095061451; R2 key archives/Earth/site-base/history_dzz_v18.0.2_full_site_without_min_big_game_images.zip (SHA-1 verified)
- PNG fallback endpoint: https://history-dzz-independent-loader.neofiter.workers.dev/earth/frame/HHMM.png
- Responsive WebP endpoints: /earth/variant/HHMM/512.webp, 1024.webp and 1600.webp.
- Browser selects WebP width with srcset/sizes; PNG remains fallback.
- Frame set: 48 local-time frames, every 30 minutes, 2000×2000 PNG.
- Frame delivery: R2 archive range reads, ZIP extraction in Worker, CRC-32 and PNG signature checked before response.
- Responsive presentation: 512/1024/1600 px WebP sources via picture/srcset, viewport sizing, aspect ratio preserved, mobile and short-height breakpoints.
- Browser behavior: local device time, refresh check every minute, retry on load failure, immutable CDN caching.
- Publication: NOT performed. Changes are isolated to work/earth-r2-prep.
- Base archive SHA-1: 08d6791f9f9d9b53fefbfc9609b5786b6c333d5d.
- Prepared archive target: release-inbox/v18.0.2/history_dzz_v18.0.2_earth_r2_prepared.zip.

- Earth JS files patched: 2 (changed: 2)
- CSS files updated: 2
- HTML pages updated: 25
- Earth script tags inserted/updated: 25

Original Box archives remain unchanged. The source archive is only modified in this staging branch.
