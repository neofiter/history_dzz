# Site 18.1 deployment and verification report

## Published version

- Site version: 18.1.
- Embedded game version: 18.0.3.9.
- Repository: `neofiter/history_dzz`, branch `main`.
- Latest production deployment commit: `e6cec83f32f9ac69673d2f728f46f3ca8d21ca52`.
- GitHub Pages workflow run: [52358573537](https://github.com/neofiter/history_dzz/actions/runs/52358573537).
- Workflow conclusion: `success`; preparation, Cloudflare WebP verification, artifact upload and Deploy all succeeded.
- Earlier favicon correction was published in commit `c103a06910c963a32451f8664e9b29cb06e3da7c` (run [52353329276](https://github.com/neofiter/history_dzz/actions/runs/52353329276)).
- Published URL: https://neofiter.github.io/history_dzz/

## Release source

- Pages source archive: `release-inbox/v18.1/site-v18.1-game-18.0.3.9-no-media.zip`.
- Archive size: 1,326,740 bytes.
- Archive SHA-256: `f91a6b0c4ae7844db77b559e4ba61a3f9a3ed024ef636c8f16d36928e3586a2a`.
- ZIP CRC test: passed.
- Build source: v17.9 source package plus current main game files.
- Earlier published Pages artifact ID: `18072429478`.
- Latest published Pages artifact ID: `18077945073`; SHA-256: `16d555e1c96e61be7e8b9170cde42323a06628c4e60df6b902acc01b2ff02455`.

## Favicon audit and correction

- The deployment source was corrected in commit `c103a06910c963a32451f8664e9b29cb06e3da7c`.
- `game/index.html` now references the canonical shared icon: `../cosmic/assets/icons/site-mark.svg`.
- Canonical SVG SHA-256: `0bb2d896c736ab8b6e164bc1cc4bfbfea5f78c09ca043bd109c6e9c1fe96a99f`.
- The published Pages artifact was downloaded and inspected after deployment.
- 25 HTML pages found; all 25 favicon references resolve to the same canonical SVG bytes.
- No missing, broken or mismatched favicon references were found.

## Cloudflare Earth delivery — WebP only

- Production bucket: `history-dzz`.
- Worker: `history-dzz-independent-loader`; final deployed version ID: `b54cd9c7be8e42c5a1c4f741c35c0fe2`.
- Full-resolution WebP copies: 48 of 48 half-hour frames, stored as `earth/full-webp/HHMM.webp`.
- Original images are 2000×2000; all WebP copies preserve 2000×2000 and were encoded at quality 90.
- Original PNG archive volumes remain unchanged in R2: `archives/Earth/Сутки.z01` (104,857,600 bytes) and `archives/Earth/Сутки.zip` (72,682,129 bytes).
- Original frame volume total: 180,743,549 bytes. Full-resolution WebP total: 32,827,036 bytes. Aggregate reduction: 81.84%.
- Individual observed reductions ranged from 61.8% to 83.2%; frame 14:30 reduced from 7,479,819 to 1,375,798 bytes (81.6%).
- Existing responsive WebP variants remain available at 512, 1024 and 1600 px for browser selection by CSS display width and device pixel ratio.
- The site loader requests only WebP. The `<picture>` source uses the responsive variants; the `<img>` fallback is the full-resolution WebP. No PNG Earth URL or PNG fallback remains in either site or game loader.
- The main site and game use byte-identical loader files (SHA-256 `4b763f6072d1447bdd780f584813bec7659c9c3aca2e001649dd0ea35b06d951`).
- The temporary conversion route and Cloudflare Images binding were removed after migration. The legacy PNG Earth route was also removed; a HEAD request to `/earth/frame/1430.png` returns HTTP 404. The permanent full-WebP and responsive WebP delivery routes remain. The original R2 source archives were not deleted.
- Conversion/verification workflow: [52356758404](https://github.com/neofiter/history_dzz/actions/runs/52356758404), successful, 48/48.
- Pages build verifies all 192 delivery endpoints (48 full-size + 144 responsive) using HTTP HEAD; all returned 200, `image/webp`, non-zero Content-Length, ETag and immutable cache headers. Validation passed in run [52358573537](https://github.com/neofiter/history_dzz/actions/runs/52358573537), including the explicit PNG-route 404 check.

## Publication checks

- `Prepare site from release archive`: success.
- `Configure GitHub Pages`: success.
- `Verify all Cloudflare Earth WebP endpoints`: success (192/192).
- `Upload Pages artifact`: success.
- `Deploy`: success; GitHub reported deployment success.
- Published artifact was downloaded and inspected: ZIP integrity passed; 25 HTML pages, 25 valid Earth loader references, no stale loader URLs, and no PNG fallback in either loader. Both loaders were byte-identical.
- Browser-based visual inspection of the public URL was not completed in this environment.

## Corrected no-media archive

A separately rebuilt corrected no-media package was created after the favicon audit:
- Filename: `site-v18.1-favicon-fixed-game-18.0.3.9-no-media.zip` (corrected package; site version remains 18.1).
- Size: 1,318,841 bytes.
- SHA-256: `e61e560ee512c8270b44d6a1e0cc4f95ec2e440ed032c922e26645728ed9e816`.
- 105 archive entries; ZIP integrity passed.
- All 25 HTML pages passed favicon and Earth-loader path validation.
- This earlier package predates the WebP-only loader update; the published Pages build overlays the current WebP-only loader through the build script. The earlier package has not been mirrored to Dropbox.

## WebP-only no-media archive handoff

- Filename: `site-v18.1-game-18.0.3.9-no-media-webp-only.zip`.
- Size: 1,326,772 bytes; 105 entries; ZIP CRC passed.
- SHA-256: `9293fa4df90d25bf276ad47b722fa8280ef4396848daa7b2fe4093168b09dd31`.
- The archive contains the WebP-only loader in both site and game paths, plus cache-busted `v=18.1-earth-webp` references on all 25 HTML pages.
- Both loader files match the published loader SHA-256 `4b763f6072d1447bdd780f584813bec7659c9c3aca2e001649dd0ea35b06d951`.
- The archive is attached to the work handoff; it has not been added to the repository release-inbox folder or mirrored to Dropbox.

## Adaptive Earth WebP update — 2000 px candidate

- Published in commit `3034a63923a8bdc8400f78c3784f5eb16f777d0b`; Pages workflow [52373276009](https://github.com/neofiter/history_dzz/actions/runs/52373276009) completed successfully.
- The adaptive `<source srcset>` now contains four candidates for each frame: 512w, 1024w, 1600w and 2000w.
- The 2000w candidate points to the existing full-resolution object `/earth/full-webp/HHMM.webp`; no duplicate R2 objects or extra storage were created.
- The browser chooses among all four widths using the computed `sizes` value and device pixel ratio. The full-resolution WebP remains the only format fallback if a selected source fails.
- Main-site and game loaders are byte-identical.
- Cache-busting query updated to `v=18.1-earth-webp-2000`.
- Pre-deploy verification passed for all 192 candidate URLs (48 frames × 4 widths), and the legacy PNG endpoint continued to return HTTP 404.
- The Pages artifact was uploaded and deployed successfully.

## Achievement mirror recovery

- Scheduled mirror workflow run: [52353787059](https://github.com/neofiter/history_dzz/actions/runs/52353787059).
- Conclusion: `success`; all four workflow steps completed.
- The Cloudflare D1 export was downloaded and validated against the achievements schema.
- The export contained 1 achievement entry.
- The GitHub mirror was updated in commit `d84e84644acc4ae4436e56638762cc60c8d4058b`; the generated timestamp is `2026-12-28T18:03:29.537Z`.

## Note on previous startup failures

Earlier Pages and scheduled achievement-sync runs on 2026-12-28 ended with `startup_failure` and zero jobs. The subsequent Pages push run `52353329276` created a job and completed successfully. The earlier failures' precise initiating cause was not exposed by the available run metadata.
