# v16 follow-up — recovery

## Resume point
Working branch: `work/site-v16-feedback-fix`  
Base checkpoint: `532b37bd3ce10d2ef35232722aed61abb65b3248`  
Production remains unchanged.

## Files
The additive patch ZIP is `SITE_V16_FOLLOWUP_PATCH_2026-12-08.zip` (SHA-256 recorded in the operation log). It contains:
- `apply_v16_followup_patch.py`
- `build_search_index_v16.py`
- `cosmic/search.html`
- `cosmic/tag-filter-v16.js`
- search index preview and thematic OCR metadata
- current confirmed logos
- 25-row manual review XLSX/CSV
- source data and QA/recovery notes

## Resume steps
1. Retrieve the corrected V16 archive `SITE_V16_FEEDBACK_FIX_2026-12-08.zip` from the prior chat; it was not mounted in this runtime.
2. Extract to a new clean folder. Preserve the archive as rollback.
3. Run `python apply_v16_followup_patch.py /path/to/site-v16`.
4. The builder regenerates search data from the target V16 event dataset.
5. Check JS/CSS, all local/remote image paths, 12 month pages, thematic pages, hashtags, apparatus filters, card counts and the 25 unresolved items.
6. Run browser visual checks at desktop and mobile widths; then archive and record SHA-256.
7. Do not merge to `main` or deploy without explicit user approval.

The 25-item table is separate and ready for manual review. No object names were inferred.
