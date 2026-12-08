# v16 feedback-fix — operation log

Date: 2026-12-08
Working branch: `work/site-v16-feedback-fix`
Base: `work/site-v16-clean-iteration`
Main / GitHub Pages: unchanged; no deployment performed.

## Checkpoints

1. Created a separate feedback-fix branch from the prior v16 work branch.
2. Recovered the v15 source inspection archive from GitHub Actions run `47987757942`, artifact `16135851016`.
3. Exported exact GitHub MIN asset paths in workflow run `48012816973`, artifact `16145572845`; verified 885 unique IDs.
4. Rebuilt v16 COSMIC using the 885-image BIG register and the new tourism/radio OCR workbook.
5. Added a new package-local build report, operation log and recovery checklist.

## Corrections applied

- Event cards now display hashtags and BIG-register location / spacecraft / instrument metadata. Spacecraft names link to official NTS OMZ/Roscosmos reference pages where a known match exists.
- Home search field is below the changing-event carousel. Search results are on `cosmic/search.html`; search covers event title, place, object, spacecraft, instrument and hashtags.
- Thematic pages are rebuilt as event-style cards: object title, hashtags, place, linked spacecraft and instrument. The submitted OCR table is used; its repeated pass overrides the 65 rechecked records.
- Golden Ring and Tourist Beauties sections are merged; eight thematic pages contain 279 cards.
- Added Roscosmos, RKS and NTS OMZ logos next to the site title.
- Added a return-to-top arrow.
- Header/title is fixed during scrolling.
- Preserved the v16 image viewer with 15% zoom increments, maximum 100%.

## QA result

- 24 HTML pages.
- 910 photo/event cards: 797 GitHub MIN and 113 BIG-only.
- 17 Telegram image cards: 5 existing cards switched to Telegram MIN/BIG, 12 new recurring cards.
- 279 thematic cards; 885 event image IDs and 365 thematic/radio OCR IDs used; 65 repeat-OCR records applied.
- 37 inline JavaScript blocks and 2 shared JS files passed Node syntax checks.
- No unmatched event MIN IDs; no Roscosmos cache MIN references; all 8 thematic page counts checked.
- 25 thematic cards have no object name extracted in the submitted OCR; these are explicitly labeled rather than guessed.
- Browser visual pass unavailable because Chromium executable is not present in the environment.

The full corrected site is packaged in the local downloadable v16 feedback-fix archive. The site HTML bundle itself is not committed to this branch, matching the prior v16 handoff rule; deployment remains user-controlled.
