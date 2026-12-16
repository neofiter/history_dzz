# QA Report — Version 0.6

## Static checks
- JavaScript syntax checked with `node --check` for `app.js`, `cards-data.js`, and `sw.js`.
- Deck source retained from 0.5; 156 unique card objects and all media paths verified.
- Duel image minimum: 300 CSS px high, approximately 253 CSS px wide at 754:895 ratio.
- Grid minimum width: 766 px; horizontal scrolling is enabled on the board when viewport width is insufficient.
- Duel cards are drawn with `deck.splice(0,5)` and each ID is tracked in `usedCardIds`; duplicate reuse throws an error.
- Level 1 wrong answer now consumes the card and advances to the next player and next card, without giving the same card to the other player.
- Browser/device visual testing remains required.

## Release status
Preview build 0.6; perform manual Android portrait/landscape tests, especially the 300 px minimum image rule and scroll behaviour.
