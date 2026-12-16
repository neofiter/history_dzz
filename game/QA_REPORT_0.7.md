# QA report — corrected version 0.7

The first ZIP named 0.7 was incorrectly packaged with 0.6 HTML/script/style references. The user correctly reported no visible changes. This corrected archive replaces it.

## Explicit visible changes
- Moved level-1 turn indicator beside the reveal button.
- Enlarged duel player labels from 9px to 18px and round instruction beside the check button from 10px to 20px.
- Setup panel background set to 70% opacity (30% transparency).
- Removed arrow span from the start button.
- Level-1 image has a hard maximum height of 550px; viewport fitting can reduce it.
- Level-1 card image now opens the same lightbox as duel images, with fitted/original-size toggle and 80%-opaque black backdrop.
- Removed skip-to-content link and hides any remaining skip link.
- Removed 150-card option.

## Preserved
- 300px minimum duel image height and 0.6 one-use card mechanics.

## Technical correction
- HTML, CSS, JS and service-worker references are now all versioned 0.7; cache name is `vzglyad-0.7`.
- This corrected ZIP must be installed as a fresh build; for an already-installed PWA, unregister the old service worker or clear site data if it continues to serve cached 0.6 assets.
