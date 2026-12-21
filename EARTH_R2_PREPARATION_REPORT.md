# Earth / Cloudflare R2 — staging preparation

- Base site archive: release-inbox/v17.9/site-source-v17.9-review.tar.xz
- Worker frame endpoint: https://history-dzz-independent-loader.neofiter.workers.dev/earth/frame/HHMM.png
- Frame set: 48 local-time frames, every 30 minutes, 2000×2000 PNG.
- Frame delivery: R2 archive range reads, ZIP extraction in Worker, CRC-32 and PNG signature checked before response.
- Responsive presentation: CSS viewport sizing, aspect ratio preserved, object-fit: contain, mobile and short-height breakpoints.
- Browser behavior: local device time, refresh check every minute, retry on load failure, immutable CDN caching.
- Publication: NOT performed. Changes are isolated to work/earth-r2-prep.

- Earth JS files patched: 1 (changed: 0)
- CSS files updated: 1
- HTML pages updated: 24
- Earth script tags inserted/updated: 24

Original Box archives remain unchanged. The source archive is only modified in this staging branch.
