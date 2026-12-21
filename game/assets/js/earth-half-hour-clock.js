/* SITE V17.3 — immediate local-time Earth frame selection, checked every minute. */
(() => {
  'use strict';

  const FRAME_BASE = 'https://history-dzz-independent-loader.neofiter.workers.dev/earth/frame/';
  const CHECK_INTERVAL_MS = 60 * 1000;
  const RETRY_INTERVAL_MS = 30 * 1000;
  const pad2 = n => String(n).padStart(2, '0');
  let displayedFrame = '';
  let requestedFrame = '';
  let pollTimer = 0;
  let retryTimer = 0;
  let requestSerial = 0;

  // The 48 source images represent local clock slots at :00 and :30.
  function frameAt(date) {
    return pad2(date.getHours()) + (date.getMinutes() < 30 ? '00' : '30');
  }

  function mount() {
    if (!document.body || document.getElementById('earth-clock-overlay')) return;

    const overlay = document.createElement('div');
    overlay.id = 'earth-clock-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.dataset.clock = 'v18.1-r2';

    const image = document.createElement('img');
    image.alt = '';
    image.decoding = 'async';
    image.loading = 'eager';
    image.fetchPriority = 'high';
    image.draggable = false;
    image.width = 2000;
    image.height = 2000;
    image.sizes = '(max-width: 700px) 90vw, 76vw';
    image.referrerPolicy = 'no-referrer';
    overlay.appendChild(image);
    document.body.insertBefore(overlay, document.body.firstChild);

    function updateFrame(force = false) {
      const frame = frameAt(new Date());
      overlay.dataset.localFrame = frame;
      if (!force && (frame === displayedFrame || frame === requestedFrame)) return;

      requestedFrame = frame;
      const serial = ++requestSerial;
      overlay.dataset.state = 'loading';

      // Assign the correctly selected URL immediately on opening, without a
      // separate preload stage that could delay or race the first display.
      image.onload = () => {
        if (serial !== requestSerial) return;
        const current = frameAt(new Date());
        if (current !== frame) {
          requestedFrame = '';
          updateFrame(true);
          return;
        }
        displayedFrame = frame;
        requestedFrame = '';
        image.dataset.frame = frame;
        overlay.dataset.displayedFrame = frame;
        overlay.dataset.state = 'ready';
        if (retryTimer) { clearTimeout(retryTimer); retryTimer = 0; }
      };
      image.onerror = () => {
        if (serial !== requestSerial) return;
        requestedFrame = '';
        overlay.dataset.state = 'retrying';
        if (retryTimer) clearTimeout(retryTimer);
        retryTimer = setTimeout(() => updateFrame(true), RETRY_INTERVAL_MS);
      };
      image.src = FRAME_BASE + frame + '.png';
    }

    // Run synchronously as soon as the document body is available.
    updateFrame(true);

    // Re-evaluate the device clock every minute; the frame changes at :00/:30.
    pollTimer = setInterval(() => updateFrame(), CHECK_INTERVAL_MS);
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
