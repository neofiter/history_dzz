/* Earth responsive WebP clock — 48 local half-hour frames, four adaptive sizes. */
(() => {
  'use strict';
  const script = document.currentScript;
  if (!script || !script.src) return;
  const ASSET_ROOT = new URL('../earth-webp/', script.src);
  const WIDTHS = [512, 1024, 1600, 2000];
  const CHECK_INTERVAL_MS = 60 * 1000;
  const RETRY_INTERVAL_MS = 30 * 1000;
  const VERSION = '1.0';
  const pad2 = value => String(value).padStart(2, '0');
  let displayedKey = '';
  let requestedKey = '';
  let requestSerial = 0;
  let dprQuery = null;

  function frameAt(date) {
    return pad2(date.getHours()) + (date.getMinutes() < 30 ? '00' : '30');
  }

  function requiredWidth(image) {
    const rectWidth = image.getBoundingClientRect().width;
    const cssWidth = rectWidth > 0
      ? rectWidth
      : Math.min(window.innerWidth * 0.6, 720, window.innerHeight * 0.6);
    const required = Math.ceil(cssWidth * Math.max(1, Number(window.devicePixelRatio) || 1));
    return WIDTHS.find(width => width >= required) || WIDTHS[WIDTHS.length - 1];
  }

  function mount() {
    if (!document.body || document.getElementById('earth-clock-overlay')) return;
    const overlay = document.createElement('div');
    overlay.id = 'earth-clock-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.dataset.clock = 'responsive-webp-v1.0';
    overlay.dataset.state = 'loading';

    const image = document.createElement('img');
    image.alt = '';
    image.decoding = 'async';
    image.loading = 'eager';
    image.fetchPriority = 'high';
    image.draggable = false;
    image.referrerPolicy = 'no-referrer';
    image.dataset.frame = '';
    image.dataset.width = '';
    overlay.appendChild(image);
    document.body.insertBefore(overlay, document.body.firstChild);

    function updateFrame(force = false) {
      const frame = frameAt(new Date());
      const width = requiredWidth(image);
      const key = frame + ':' + width;
      overlay.dataset.localFrame = frame;
      overlay.dataset.requiredWidth = String(width);
      if (!force && (key === displayedKey || key === requestedKey)) return;

      requestedKey = key;
      const serial = ++requestSerial;
      overlay.dataset.state = 'loading';
      const fallbackWidths = WIDTHS.filter(candidate => candidate <= width).reverse();
      let fallbackIndex = 0;

      function loadCandidate(candidateWidth) {
        image.onload = () => {
          if (serial !== requestSerial) return;
          if (frameAt(new Date()) !== frame) {
            requestedKey = '';
            updateFrame(true);
            return;
          }
          displayedKey = frame + ':' + candidateWidth;
          requestedKey = '';
          image.dataset.frame = frame;
          image.dataset.width = String(candidateWidth);
          overlay.dataset.displayedFrame = frame;
          overlay.dataset.displayedWidth = String(candidateWidth);
          overlay.dataset.state = 'ready';
          if (retryTimer) {
            clearTimeout(retryTimer);
            retryTimer = 0;
          }
        };
        image.onerror = () => {
          if (serial !== requestSerial) return;
          fallbackIndex += 1;
          if (fallbackIndex < fallbackWidths.length) {
            loadCandidate(fallbackWidths[fallbackIndex]);
            return;
          }
          requestedKey = '';
          overlay.dataset.state = 'retrying';
          if (retryTimer) clearTimeout(retryTimer);
          retryTimer = window.setTimeout(() => updateFrame(true), RETRY_INTERVAL_MS);
        };
        image.src = new URL(
          candidateWidth + '/' + frame + '.webp?v=' + VERSION,
          ASSET_ROOT
        ).href;
      }
      loadCandidate(fallbackWidths[0]);
    }

    let retryTimer = 0;
    function refreshDprWatcher() {
      if (!window.matchMedia) return;
      if (dprQuery) {
        if (dprQuery.removeEventListener) dprQuery.removeEventListener('change', onDprChange);
        else if (dprQuery.removeListener) dprQuery.removeListener(onDprChange);
      }
      dprQuery = window.matchMedia('(resolution: ' + (window.devicePixelRatio || 1) + 'dppx)');
      if (dprQuery.addEventListener) dprQuery.addEventListener('change', onDprChange);
      else if (dprQuery.addListener) dprQuery.addListener(onDprChange);
    }
    function onDprChange() {
      refreshDprWatcher();
      updateFrame(true);
    }

    updateFrame(true);
    refreshDprWatcher();
    window.addEventListener('resize', () => updateFrame());
    window.addEventListener('orientationchange', () => updateFrame(true));
    window.addEventListener('pageshow', () => updateFrame(true));
    window.addEventListener('focus', () => updateFrame(true));
    window.addEventListener('online', () => updateFrame(true));
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) updateFrame(true);
    });
    window.setInterval(() => updateFrame(), CHECK_INTERVAL_MS);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount, { once: true });
  } else {
    mount();
  }
})();