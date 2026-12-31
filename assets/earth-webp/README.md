# Earth WebP assets

Offline copy of the complete half-hour Earth image set for future integration into the site.

- 48 frames: every hour at :00 and :30.
- Four square WebP sizes per frame: 512, 1024, 1600 and 2000 pixels.
- 192 images total.
- Files are grouped by width: WIDTH/HHMM.webp.
- manifest.json records source URL, dimensions, file size and SHA-256 for each image.
- SHA256SUMS provides a separate checksum list.

The 2000 px set is the original full-resolution WebP from the source bucket. The 512/1024/1600 px variants are downloaded from the responsive image endpoints. The copy in this repository is static; the live site is not configured to load these files.
