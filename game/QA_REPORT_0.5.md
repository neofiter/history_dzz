# QA Report — Version 0.5

Date: 2026-12-14

## Static checks passed
- `node --check app.js` — passed.
- `node --check cards-data.js` — passed.
- `node --check sw.js` — passed.
- 156 game objects: 155 archive IDs 1–109, 111–156 plus separate `extra-110`; all IDs unique.
- All 156 face and 156 photo file references resolve.
- Level 1 deck selector remains 30/60/90/120/150/all.
- New stylesheet linked in HTML and included in Service Worker precache. Cache key is `vzglyad-0.5`.
- Dynamic fit functions are bound to window resize, orientation changes, and `visualViewport` changes.
- Primary button background is explicitly opaque; the card and duel image CSS preserve image proportions with `object-fit: contain`.

## Browser / device tests not completed
- Chromium headless invocation timed out before returning the document; no claim of successful visual browser validation is made.
- Actual viewport-fit measurements on Android/iOS remain to be tested on devices.
- Manually verify portrait and landscape layouts, with and without the on-screen keyboard, both before and after answers are checked.

## Release status
Preview build only; not a final approved release until on-device layout checks pass.
