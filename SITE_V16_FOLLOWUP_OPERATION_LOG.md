# v16 follow-up — operation log

Date: 2026-12-08  
Working branch: `work/site-v16-feedback-fix`  
Base checkpoint before follow-up: `532b37bd3ce10d2ef35232722aed61abb65b3248`  
Production: `main` and GitHub Pages unchanged; no deployment.

## Completed in this follow-up work session

- Prepared an additive patch package with a search/results page, search-index builder, tag normalizer, spacecraft/instrument filter links, homepage search placement under the carousel, current user-confirmed logos, and return-to-top control.
- The builder reads the corrected target V16 `cosmic/events-data.js` when the patch is applied, preserving V16-only entries instead of replacing them with V15 data.
- Search results include event metadata and join thematic OCR metadata to the exact GitHub thematic MIN manifest.
- Created a 25-row manual review workbook and CSV with 31 fields: 8 fortress/kremlin, 13 monastery, 4 tourist-beauty cards. It includes primary OCR, available repeated OCR fields, place/object status, spacecraft/instrument, basis, full HTML caption, BIG/MIN names and links, hash, confidence, comments and provenance.
- Retrieved current logo files from Box `/Сайт/Лого`; user confirmed these are current.

## QA / limitations

- Smoke-tested the patch against the recovered V15 inspection fixture: 898 event records, 885 unique image IDs, 898 metadata matches, 785 GitHub Raw MINs in that V15 fixture, 365 thematic OCR rows.
- 54 fixture HTML pages parsed; 24 COSMIC/collection pages in the fixture received logos and return-to-top; CSS errors 0; local search-page references missing 0; JS and Python syntax checks passed; XLSX integrity passed.
- This is fixture QA, not a visual browser pass; Chromium is unavailable.
- The corrected V16 ZIP from the previous chat was not present in the current runtime. The patch has not yet been applied to the actual corrected V16 bundle. It is not marked integrated.
- The 25 object titles remain for manual visual identification; no guessed names were inserted.

## Local deliverables / checksums

- Patch ZIP: `SITE_V16_FOLLOWUP_PATCH_2026-12-08.zip`
- Patch ZIP SHA-256: `ecce8ead902bd5f8a2d3ee3f1a02a849f70a05bdc1312e581e2234e4ead41f56`
- Manual review XLSX SHA-256: `f70239ba042933de3fe0589a4112c9afc0823088c608fec34f8a6e8185fb35a3`
- Manual review CSV SHA-256: `8cd36ab874cfcc597e4b4dd754155d10b54b2db84b9f817f98814e96a80d7df1`

Next: attach the corrected V16 archive, apply the patch to a clean copy, run full QA and browser visual review, create a new checkpoint/archive, and wait for user approval before publishing.
