# Site 18.1 deployment and verification report

## Published version

- Site version: 18.1.
- Embedded game version: 18.0.3.9.
- Repository: `neofiter/history_dzz`, branch `main`.
- Deployment commit: `c103a06910c963a32451f8664e9b29cb06e3da7c`.
- GitHub Pages workflow run: [52353329276](https://github.com/neofiter/history_dzz/actions/runs/52353329276).
- Workflow conclusion: `success`; the `Deploy` step reported success.
- Published URL: https://neofiter.github.io/history_dzz/

## Release source

- Pages source archive: `release-inbox/v18.1/site-v18.1-game-18.0.3.9-no-media.zip`.
- Archive size: 1,326,740 bytes.
- Archive SHA-256: `f91a6b0c4ae7844db77b559e4ba61a3f9a3ed024ef636c8f16d36928e3586a2a`.
- ZIP CRC test: passed.
- Build source: v17.9 source package plus current main game files.
- Published Pages artifact ID: `18072429478`.
- Published artifact ZIP SHA-256: `41da565c3c0e3d91c4bea0eb356c3c70b3c0a9b22c6f85b9c848e9821fe0bb8b`.

## Favicon audit and correction

- The deployment source was corrected in commit `c103a06910c963a32451f8664e9b29cb06e3da7c`.
- `game/index.html` now references the canonical shared icon: `../cosmic/assets/icons/site-mark.svg`.
- Canonical SVG SHA-256: `0bb2d896c736ab8b6e164bc1cc4bfbfea5f78c09ca043bd109c6e9c1fe96a99f`.
- The published Pages artifact was downloaded and inspected after deployment.
- 25 HTML pages found; all 25 favicon references resolve to the same canonical SVG bytes.
- No missing, broken or mismatched favicon references were found.

## Cloudflare Earth delivery

- Shared loader: `cosmic/assets/js/earth-half-hour-clock.js`.
- Worker base: `https://history-dzz-independent-loader.neofiter.workers.dev/earth/`.
- WebP variants: 512, 1024 and 1600 px, chosen by the browser using display width and device pixel ratio.
- PNG fallback: 2000×2000.
- The deployed Pages artifact contains the Earth loader on all 25 HTML pages; all 25 script references resolve to an included JavaScript file.
- The live R2 variants and PNG fallback were verified by the successful build workflow run [52238986914](https://github.com/neofiter/history_dzz/actions/runs/52238986914).
- This verifies the worker-backed image endpoints in CI and the published code references; it does not constitute a visual browser test of every page.

## Publication checks

- `Prepare site from release archive`: success.
- `Configure GitHub Pages`: success.
- `Upload Pages artifact`: success.
- `Deploy`: success; GitHub reported deployment success.
- Published artifact was downloaded and inspected: ZIP integrity passed; 25 HTML pages, 25 valid favicon references, and 25 valid Earth loader references.
- Visual browser review of the public URL was not completed in this environment.

## Corrected no-media archive

A separately rebuilt corrected no-media package was created after the favicon audit:
- Filename: `site-v18.1-favicon-fixed-game-18.0.3.9-no-media.zip` (corrected package; site version remains 18.1).
- Size: 1,318,841 bytes.
- SHA-256: `e61e560ee512c8270b44d6a1e0cc4f95ec2e440ed032c922e26645728ed9e816`.
- 105 archive entries; ZIP integrity passed.
- All 25 HTML pages passed favicon and Earth-loader path validation.
- This corrected package is attached to the work handoff; it has not been added to the repository release-inbox folder or mirrored to Dropbox.

## Achievement mirror recovery

- Scheduled mirror workflow run: [52353787059](https://github.com/neofiter/history_dzz/actions/runs/52353787059).
- Conclusion: `success`; all four workflow steps completed.
- The Cloudflare D1 export was downloaded and validated against the achievements schema.
- The export contained 1 achievement entry.
- The GitHub mirror was updated in commit `d84e84644acc4ae4436e56638762cc60c8d4058b`; the generated timestamp is `2026-12-28T18:03:29.537Z`.

## Note on previous startup failures

Earlier Pages and scheduled achievement-sync runs on 2026-12-28 ended with `startup_failure` and zero jobs. The subsequent Pages push run `52353329276` created a job and completed successfully. The earlier failures' precise initiating cause was not exposed by the available run metadata.
