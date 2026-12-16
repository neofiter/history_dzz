# QA Report — Version 0.4

## Passed static checks
- `node --check app.js`, `node --check cards-data.js`, `node --check sw.js`.
- 156 game objects: 155 archived IDs (1–109, 111–156), no numeric 110, one standalone `extra-110`.
- Every referenced face/photo file exists.
- Additional duel photo dimensions exactly 754×895, matching archive photo dimensions; question face exactly 826×1298.
- Source v17.9 CSS, global theme, Earth clock script and all three organization logos included.
- Header navigation labels, partner labels, footer copyright text checked in markup.
- Level 1 options are 30/60/90/120/150/all; selection is used to slice shuffled deck; progress uses selected deck length.
- Service Worker cache bumped to `vzglyad-0.4`.

## Not yet tested
- Full browser interaction for both game modes, scoring, manual grading, rounds and lightbox.
- Visual comparison at desktop/mobile breakpoints and real Android PWA installation.

Status: preview build, not final release.
