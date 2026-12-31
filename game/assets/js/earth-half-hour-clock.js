/* Shared responsive Earth loader for the site and «Взгляд из космоса». */
(() => {
  'use strict';

  const LOADER_VERSION = '18.1.0';
  const WIDTHS = [512, 1024, 1600, 2000];
  const CHECK_INTERVAL_MS = 60 * 1000;
  const RETRY_INTERVAL_MS = 30 * 1000;
  const RESIZE_DEBOUNCE_MS = 160;
  const scriptUrl = document.currentScript && document.currentScript.src
    ? document.currentScript.src
    : location.href;
  const ASSET_BASE = new URL('../../../assets/earth-webp/', scriptUrl).href;
  const pad2 = value => String(value).padStart(2, '0');

  let displayedKey = '';
  let requestedKey = '';
  let retryTimer = 0;
  let resizeTimer = 0;
  let requestSerial = 0;

  // The 48 frames correspond to the device's local time at :00 and :30.
  function frameAt(date) {
    return pad2(date.getHours()) + (date.getMinutes() < 30 ? '00' : '30');
  }

  // Pick the smallest image that covers the rendered image size at device DPR.
  function renderedPixelTarget(image) {
    const rect = image.getBoundingClientRect();
    let cssPixels = Math.max(rect.width || 0, rect.height || 0);

    if (!cssPixels) {
      const viewportFallback = Math.min(window.innerWidth * 0.6, 720);
      cssPixels = window.innerWidth <= 560
        ? Math.min(viewportFallback, 420)
        : viewportFallback;
    }

    const dpr = Math.max(1, Number(window.devicePixelRatio) || 1);
    return Math.max(1, Math.ceil(cssPixels * dpr));
  }

  function widthForViewport(image) {
    const target = renderedPixelTarget(image);
    return WIDTHS.find(width => width >= target) || WIDTHS[WIDTHS.length - 1];
  }

  function mount() {
    if (!document.body || document.getElementById('earth-clock-overlay')) return;

    const overlay = document.createElement('div');
    overlay.id = 'earth-clock-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.dataset.clock = LOADER_VERSION;

    const image = document.createElement('img');
    image.alt = '';
    image.decoding = 'async';
    image.loading = 'eager';
    image.fetchPriority = 'high';
    image.draggable = false;
    image.referrerPolicy = 'no-referrer';
    overlay.appendChild(image);
    document.body.insertBefore(overlay, document.body.firstChild);

    function updateFrame(force = false) {
      const frame = frameAt(new Date());
      const width = widthForViewport(image);
      const key = frame + ':' + width;
      overlay.dataset.localFrame = frame;
      overlay.dataset.requestedWidth = String(width);

      if (key === displayedKey) return;
      if (!force && key === requestedKey) return;

      if (retryTimer) {
        clearTimeout(retryTimer);
        retryTimer = 0;
      }

      requestedKey = key;
      const serial = ++requestSerial;
      overlay.dataset.state = 'loading';

      image.onload = () => {
        if (serial !== requestSerial) return;

        const currentFrame = frameAt(new Date());
        const currentWidth = widthForViewport(image);
        if (currentFrame !== frame || currentWidth !== width) {
          requestedKey = '';
          updateFrame(true);
          return;
        }

        displayedKey = key;
        requestedKey = '';
        image.dataset.frame = frame;
        image.dataset.width = String(width);
        overlay.dataset.displayedFrame = frame;
        overlay.dataset.displayedWidth = String(width);
        overlay.dataset.state = 'ready';
      };

      image.onerror = () => {
        if (serial !== requestSerial) return;
        requestedKey = '';
        displayedKey = '';
        overlay.dataset.state = 'retrying';
        if (retryTimer) clearTimeout(retryTimer);
        retryTimer = window.setTimeout(() => updateFrame(true), RETRY_INTERVAL_MS);
      };

      const imageUrl = new URL(width + '/' + frame + '.webp?v=' + LOADER_VERSION, ASSET_BASE);
      image.src = imageUrl.href;
    }

    function scheduleViewportCheck() {
      if (resizeTimer) clearTimeout(resizeTimer);
      resizeTimer = window.setTimeout(() => {
        resizeTimer = 0;
        updateFrame();
      }, RESIZE_DEBOUNCE_MS);
    }

    updateFrame(true);
    window.setInterval(() => updateFrame(), CHECK_INTERVAL_MS);
    window.addEventListener('resize', scheduleViewportCheck, { passive: true });
    window.addEventListener('orientationchange', scheduleViewportCheck, { passive: true });
    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', scheduleViewportCheck, { passive: true });
    }

    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) updateFrame(true);
    });
    window.addEventListener('pageshow', () => updateFrame(true));
    window.addEventListener('focus', () => updateFrame(true));
    window.addEventListener('online', () => updateFrame(true));
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount, { once: true });
  } else {
    mount();
  }
})();
