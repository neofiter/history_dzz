# История в космоснимках

## Начать работу

**Откройте [START_HERE.md](./START_HERE.md)** — короткую навигацию по документации, основным статусам проекта и правилам нового чата.

Канонический источник состояния — [мастер-инструкция в Dropbox Paper](https://www.dropbox.com/scl/fi/kik2f1s5pd36kvboxavew/00.paper?dl=0). GitHub содержит её резервную копию и исходники/ресурсы сайта.

Перед любой загрузкой, заменой файла, распаковкой архива или публикацией обязательно следуйте [техническому регламенту Dropbox Paper v1.2](https://www.dropbox.com/scl/fi/kt33d0yrcggt1j7686vq6/01-GitHub-v1.2.paper?rlkey=vbffgoq1rnjx5iaqkruucie1o&dl=0).

Подробная резервная копия мастер-инструкции: [CHAT_HANDOFF_MASTER_DZZ.md](./CHAT_HANDOFF_MASTER_DZZ.md).

## Рабочая исходная версия 18.0

Для следующих изменений принята облегчённая кодовая база [SITE_V18.0_NO_MIN_BIG_GAME_CARDS.zip](./VERSION_18.0_NO_MEDIA_BASELINE.md). В архиве отсутствуют MIN, BIG и изображения игровых карточек; корпоративные логотипы сохранены. Это не готовый production-пакет. Перед публикацией необходимо восстановить необходимые медиаресурсы и выполнить полный QA.

## Параллельная площадка Cloudflare Pages

- Pages project: `history-dzz`
- Preview URL: https://history-dzz.pages.dev
- Source: `neofiter/history_dzz`, branch `main`
- Cloudflare Pages подключён как параллельная площадка; автоматическая production-сборка для поддомена `pages.dev` включена.
- GitHub Pages остаётся действующей основной публикацией. Не менять домен/DNS и не переносить BIG/MIN или источники изображений Роскосмоса без отдельного согласия пользователя.
- Cloudflare build command распаковывает `site-source-v13-full.tar.xz` в `_site` и добавляет `assets/min`.
