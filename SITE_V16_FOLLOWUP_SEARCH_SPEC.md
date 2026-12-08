# v16 follow-up search / tag behavior

- Home search field: directly below the rotating-event carousel.
- Results page: `cosmic/search.html`; query field remains on the results page.
- Results layout: V15 event-card pattern (image, date, title, caption metadata, tag chips).
- Search fields: title, place, object, spacecraft, instrument, hashtag and thematic section.
- Spacecraft and instrument labels are filter links; click opens a results collection filtered by that exact value.
- Hashtag normalization: NFC, lowercase, alias canonicalization, punctuation/space to hyphen, collapse hyphens, deduplicate. Preserve source `hashtags`/`tags` from target V16 when available; create standard archive tags only when source tags are absent.
- Thematic search joins 365 OCR metadata rows with the exact 279-row GitHub MIN manifest. MIN URLs are read from that manifest, not synthesized.
- Current logo files were user-confirmed and are copied unchanged; CSS places them on a light backing so transparent dark marks remain legible.
- The patch is additive and local. No production publish.
