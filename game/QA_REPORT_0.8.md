# QA Report — 0.8

- Imported 156 duel answers from Dropbox workbook column «Ответы в Дуэли». For rows with shorter TSV width, the last non-empty cell was used; no row was blank.
- `extra-110` maps to workbook row 110; no retired numeric card ID 110 is reused.
- Duel checking accepts comma-separated alternatives, ignores case and ё/e, and tolerates inflectional endings and small typographical errors.
- Save state includes player names, level, deck order, cursor, turn, scores, duel round cards, typed answers, grades, checked/done state. Restore runs on reload.
- Common image viewer applies to both levels, screen-fit / original-size toggle, 80%-opaque dark backdrop (20% transparency).
- Must still run browser QA for reload at each phase and fuzzy-match edge cases on Android.
