# v16 feedback-fix — recovery / resume

## Checkpoint
Branch: `work/site-v16-feedback-fix`
Base branch: `work/site-v16-clean-iteration`
Production: `main` and GitHub Pages were not modified.

## Inputs and exact sources
- v15 source artifact: workflow run `47987757942`, artifact `16135851016` (`site-v15-source-inspection.zip`).
- Exact GitHub MIN path index: workflow run `48012816973`, artifact `16145572845` (`v16-image-path-index.json`, 885 IDs).
- BIG event register: user-provided `BIG_extraction_register (1).xlsx`.
- Thematic OCR: user-provided `BIG_MIN_Туризм_65_повторное_OCR_сравнение.xlsx` (325 tourism + 40 radio rows; 65 repeat OCR rows).

## Resume steps
1. Continue only on `work/site-v16-feedback-fix`.
2. Retrieve the latest local package `SITE_V16_FEEDBACK_FIX_2026-12-08.zip` from the conversation attachment if needed.
3. For a fresh build, place source files at:
   - `source/unpacked/site-v15-source/`
   - `source/BIG_extraction_register.xlsx`
   - `source/BIG_MIN_Tourism_OCR.xlsx`
   - `source/v16-image-path-index.json`
   - `source/logos/roscosmos.png`, `rks.png`, `ntsomz.png`
4. Run `python build_v16_feedback.py`, then `python postprocess_v16_feedback.py`.
5. Run the included QA script and compare the build report; do not skip JavaScript syntax or image-ID checks.
6. Keep production unchanged unless the user explicitly authorizes publication.

The site build is a local package; the branch contains the image-index export workflow and recovery documentation, not the built HTML site.
