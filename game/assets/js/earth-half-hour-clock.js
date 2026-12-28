/* SITE V18.1 — adaptive WebP-only local-time Earth frames from Cloudflare R2. */
(() => {
  'use strict';

  const FULL_WEBP_BASE = 'https://history-dzz-independent-loader.neofiter.workers.dev/earth/full-webp/';
  const WEBP_BASE = 'https://history-dzz-independent-loader.neofiter.workers.dev/earth/variant/';
  const CHECK_INTERVAL_MS = 60 * 1000;
  const RETRY_INTERVAL_MS = 30 * 1000;
  const pad2 = value => String(value).padStart(2, '0');

  let displayedFrame = '';
  let requestedFrame = '';
  let retryTimer = 0;
  let requestSerial = 0;

  // Frame selection follows the device's local timezone and switches at :00/:30.
  function frameAt(date) {
    return pad2(date.getHours()) + (date.getMinutes() < 30 ? '00' : '30');
  }

  // The actual CSS image width becomes the sizes value. The browser then
  // chooses 512/1024/1600/2000 WebP according to viewport dimensions and DPR.
  function displayWidth() {
    const viewportWidth = document.documentElement.clientWidth || window.innerWidth;
    const viewportHeight = window.innerHeight;
    let width;

    if (viewportHeight <= 500) {
      width = Math.min(viewportWidth * 0.58, viewportHeight * 0.58, 620);
    } else if (viewportWidth <= 700) {
      width = Math.min(viewportWidth * 0.90, 640, viewportHeight * 0.62);
    } else {
      width = Math.min(viewportWidth * 0.76, 760, viewportHeight * 0.66);
    }

    return Math.max(1, Math.round(width)) + 'px';
  }

  function mount() {
    if (!document.body || document.getElementById('earth-clock-overlay')) return;

    const overlay = document.createElement('div');
    overlay.id = 'earth-clock-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.dataset.clock = 'v18.1-r2-webp-2000';

    const picture = document.createElement('picture');
    picture.style.display = 'block';

    const source = document.createElement('source');
    source.type = 'image/webp';
    picture.appendChild(source);

    const image = document.createElement('img');
    image.alt = '';
    image.decoding = 'async';
    image.loading = 'eager';
    image.fetchPriority = 'high';
    image.draggable = false;
    image.width = 2000;
    image.height = 2000;
    image.referrerPolicy = 'no-referrer';
    picture.appendChild(image);

    overlay.appendChild(picture);
    document.body.insertBefore(overlay, document.body.firstChild);

    function updateImageSizes() {
      const size = displayWidth();
      source.sizes = size;
      image.sizes = size;
    }

    function updateFrame(force = false) {
      const frame = frameAt(new Date());
      overlay.dataset.localFrame = frame;
      updateImageSizes();

      if (!force && (frame === displayedFrame || frame === requestedFrame)) return;

      requestedFrame = frame;
      const serial = ++requestSerial;
      let fullSizeFallbackUsed = false;
      overlay.dataset.state = 'loading';

      image.onload = () => {
        if (serial !== requestSerial) return;

        const currentFrame = frameAt(new Date());
        if (currentFrame !== frame) {
          requestedFrame = '';
          updateFrame(true);
          return;
        }

        displayedFrame = frame;
        requestedFrame = '';
        image.dataset.frame = frame;
        overlay.dataset.displayedFrame = frame;
        overlay.dataset.state = 'ready';

        if (retryTimer) {
          clearTimeout(retryTimer);
          retryTimer = 0;
        }
      };

      image.onerror = () => {
        if (serial !== requestSerial) return;

        // If a responsive size fails, retry the same frame as the original-size WebP.
        if (!fullSizeFallbackUsed) {
          fullSizeFallbackUsed = true;
          source.removeAttribute('srcset');
          image.src = FULL_WEBP_BASE + frame + '.webp';
          return;
        }

        requestedFrame = '';
        overlay.dataset.state = 'retrying';
        if (retryTimer) clearTimeout(retryTimer);
        retryTimer = setTimeout(() => updateFrame(true), RETRY_INTERVAL_MS);
      };

      source.srcset =
        WEBP_BASE + frame + '/512.webp 512w, ' +
        WEBP_BASE + frame + '/1024.webp 1024w, ' +
        WEBP_BASE + frame + '/1600.webp 1600w, ' +
        FULL_WEBP_BASE + frame + '.webp 2000w';
      updateImageSizes();

      // The full-resolution WebP is the only fallback format.
      image.src = FULL_WEBP_BASE + frame + '.webp';
    }

    updateFrame(true);
    window.addEventListener('resize', updateImageSizes, { passive: true });
    window.addEventListener('orientationchange', updateImageSizes, { passive: true });
    window.addEventListener('pageshow', () => updateFrame(true));
    window.addEventListener('focus', () => updateFrame(true));
    window.addEventListener('online', () => updateFrame(true));
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) updateFrame(true);
    });
    setInterval(() => updateFrame(), CHECK_INTERVAL_MS);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount, { once: true });
  } else {
    mount();
  }
})();
