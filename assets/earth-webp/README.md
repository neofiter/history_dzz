# Earth WebP assets

Static, self-hosted Earth frames used by the main site and the game.

- 48 frames: every hour at :00 and :30, selected using the device's local time.
- Four square WebP renditions per frame: 512, 1024, 1600 and 2000 pixels.
- 192 images total; 57,720,690 bytes in the original set.
- Files are grouped by width: WIDTH/HHMM.webp.
- manifest.json records source URL, dimensions, file size and SHA-256 for each image.
- SHA256SUMS provides a separate checksum list.

The shared loader selects the smallest rendition that covers the displayed image size multiplied by devicePixelRatio. It re-evaluates the rendition on viewport resize, orientation changes and display-density changes, and refreshes the frame every minute. It loads only the current frame at the selected size; it does not preload the other renditions.

GitHub Pages publishes this folder at /assets/earth-webp/. The same loader runs on the main site's home/calendar/collection pages and on the game page. Earth images are served directly from the repository's static assets; no Cloudflare R2 runtime request and no PNG fallback are used.
