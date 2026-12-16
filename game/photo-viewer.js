/* V17.4 — full-screen BIG image viewer with anchored zoom, pointer drag and pinch. */
(() => {
  'use strict';
  if (window.__historyDzzPhotoViewerReady) return;
  window.__historyDzzPhotoViewerReady = true;

  const viewer = document.createElement('div');
  viewer.className = 'photo-viewer';
  viewer.hidden = true;
  viewer.setAttribute('aria-hidden', 'true');
  viewer.innerHTML = `
    <section class="photo-viewer__dialog" role="dialog" aria-modal="true" aria-label="Просмотр спутникового изображения, максимальное увеличение 100 процентов" tabindex="-1">
      <div class="photo-viewer__toolbar" role="toolbar" aria-label="Управление масштабом изображения">
        <span class="photo-viewer__status" aria-live="polite">Подготовка изображения</span>
        <button class="photo-viewer__button" type="button" data-viewer-action="minus" aria-label="Уменьшить изображение" title="Уменьшить (−)">−</button>
        <button class="photo-viewer__button" type="button" data-viewer-action="actual" aria-label="Показать масштаб 100 процентов" title="Масштаб 100%">100%</button>
        <button class="photo-viewer__button" type="button" data-viewer-action="plus" aria-label="Увеличить изображение" title="Увеличить (+)">+</button>
        <button class="photo-viewer__button" type="button" data-viewer-action="fit" aria-label="Вписать изображение в экран" title="Вписать в экран (0)">Вписать</button>
        <button class="photo-viewer__button photo-viewer__button--close" type="button" data-viewer-action="close" aria-label="Закрыть просмотр" title="Закрыть (Esc)">×</button>
      </div>
      <div class="photo-viewer__stage" tabindex="0" role="group" aria-label="Изображение. Удерживайте и перемещайте указатель для панорамирования; масштабируйте кликом или сведением двух пальцев">
        <img class="photo-viewer__image" alt="" draggable="false" hidden>
        <div class="photo-viewer__loading">Загружаем оригинал BIG…</div>
        <div class="photo-viewer__error" hidden>Не удалось загрузить оригинал. Проверьте подключение и попробуйте ещё раз.</div>
      </div>
      <div class="photo-viewer__caption"></div>
    </section>`;
  document.body.appendChild(viewer);

  const dialog = viewer.querySelector('.photo-viewer__dialog');
  const stage = viewer.querySelector('.photo-viewer__stage');
  const image = viewer.querySelector('.photo-viewer__image');
  const status = viewer.querySelector('.photo-viewer__status');
  const loading = viewer.querySelector('.photo-viewer__loading');
  const error = viewer.querySelector('.photo-viewer__error');
  const caption = viewer.querySelector('.photo-viewer__caption');
  const closeButton = viewer.querySelector('[data-viewer-action="close"]');

  let previousFocus = null;
  let previousScrollY = 0;
  let currentScale = null; // null = fit-to-screen; 1 = original pixel dimensions.
  let currentUrl = '';
  let clickSuppressedUntil = 0;
  const activePointers = new Map();
  let dragState = null;
  let pinchState = null;

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const formatScale = value => `${Math.round(value * 100)}%`;
  const imageSize = () => `${image.naturalWidth.toLocaleString('ru-RU')} × ${image.naturalHeight.toLocaleString('ru-RU')} px`;

  function fitScale() {
    if (!image.naturalWidth || !image.naturalHeight) return 1;
    const availableWidth = Math.max(160, stage.clientWidth - 24);
    const availableHeight = Math.max(160, stage.clientHeight - 24);
    return Math.min(1, availableWidth / image.naturalWidth, availableHeight / image.naturalHeight);
  }

  function updateStatus() {
    if (!image.naturalWidth) return;
    status.textContent = currentScale === null
      ? `Вписано · ${imageSize()}`
      : `${formatScale(currentScale)} · ${imageSize()}`;
    image.classList.toggle('is-maxed', currentScale === 1);
  }

  function centerFocus() {
    const r = stage.getBoundingClientRect();
    return { x: r.left + stage.clientWidth / 2, y: r.top + stage.clientHeight / 2 };
  }

  function applyScale(value, focus = null, savedPoint = null) {
    if (!image.naturalWidth || image.hidden) return;
    if (value === null) {
      currentScale = null;
      stage.classList.remove('is-scaled', 'is-overflowing', 'is-dragging');
      image.style.width = '';
      image.style.height = '';
      stage.scrollTop = 0;
      stage.scrollLeft = 0;
      updateStatus();
      return;
    }

    const nextScale = clamp(value, .12, 1);
    const point = focus || centerFocus();
    const before = image.getBoundingClientRect();
    const u = savedPoint ? savedPoint.u : clamp((point.x - before.left) / Math.max(1, before.width), 0, 1);
    const v = savedPoint ? savedPoint.v : clamp((point.y - before.top) / Math.max(1, before.height), 0, 1);

    currentScale = nextScale;
    const width = Math.round(image.naturalWidth * nextScale);
    const height = Math.round(image.naturalHeight * nextScale);
    stage.classList.add('is-scaled');
    image.style.width = `${width}px`;
    image.style.height = `${height}px`;
    stage.classList.toggle('is-overflowing', width > stage.clientWidth || height > stage.clientHeight);
    updateStatus();

    // Keep the same point of the photograph under the pointer/finger as the image changes size.
    requestAnimationFrame(() => {
      if (viewer.hidden || image.hidden || currentScale !== nextScale) return;
      const after = image.getBoundingClientRect();
      stage.scrollLeft += after.left + u * after.width - point.x;
      stage.scrollTop += after.top + v * after.height - point.y;
      stage.classList.toggle('is-overflowing', image.offsetWidth > stage.clientWidth || image.offsetHeight > stage.clientHeight);
    });
  }

  function zoomBy(delta, focus = null) {
    if (!image.naturalWidth || image.hidden) return;
    const base = currentScale === null ? fitScale() : currentScale;
    applyScale(base + delta, focus || centerFocus());
  }

  function setLoading() {
    image.hidden = true;
    loading.hidden = false;
    error.hidden = true;
    status.textContent = 'Загрузка BIG…';
  }

  function openViewer(url, title, sourceLink) {
    if (!url) return;
    previousFocus = sourceLink || document.activeElement;
    previousScrollY = window.scrollY || document.documentElement.scrollTop || 0;
    currentUrl = url;
    currentScale = null;
    activePointers.clear(); dragState = null; pinchState = null;
    caption.textContent = title || 'Оригинальное спутниковое изображение';
    image.alt = title || 'Оригинальное спутниковое изображение';
    image.style.width = ''; image.style.height = '';
    stage.classList.remove('is-scaled', 'is-overflowing', 'is-dragging');
    stage.scrollTop = 0; stage.scrollLeft = 0;
    setLoading();
    viewer.hidden = false;
    viewer.setAttribute('aria-hidden', 'false');
    document.documentElement.classList.add('photo-viewer-open');
    document.body.classList.add('photo-viewer-open');
    closeButton.focus({preventScroll:true});
    image.onload = () => {
      if (currentUrl !== url) return;
      loading.hidden = true; error.hidden = true; image.hidden = false;
      applyScale(null);
    };
    image.onerror = () => {
      if (currentUrl !== url) return;
      loading.hidden = true; image.hidden = true; error.hidden = false;
      status.textContent = 'Изображение недоступно';
    };
    image.src = url;
  }

  function closeViewer() {
    if (viewer.hidden) return;
    viewer.hidden = true;
    viewer.setAttribute('aria-hidden', 'true');
    document.documentElement.classList.remove('photo-viewer-open');
    document.body.classList.remove('photo-viewer-open');
    currentUrl = '';
    activePointers.clear(); dragState = null; pinchState = null;
    image.onload = null; image.onerror = null;
    image.removeAttribute('src'); image.hidden = true;
    if (previousFocus && previousFocus.isConnected) previousFocus.focus({preventScroll:true});
    window.scrollTo(0, previousScrollY);
  }

  // Game cards call the same viewer used by site v17.9; keep the image source unchanged.
  window.openGamePhoto = (url, title, sourceElement) => openViewer(url, title, sourceElement || document.activeElement);

  viewer.addEventListener('click', event => {
    if (event.target === viewer) closeViewer();
    const button = event.target.closest('[data-viewer-action]');
    if (!button) return;
    switch (button.dataset.viewerAction) {
      case 'close': closeViewer(); break;
      case 'fit': applyScale(null); break;
      case 'actual': applyScale(1, centerFocus()); break;
      case 'plus': zoomBy(.2); break;
      case 'minus': zoomBy(-.2); break;
    }
  });

  function pointerCenter(points) {
    return { x: (points[0].x + points[1].x) / 2, y: (points[0].y + points[1].y) / 2 };
  }
  function pointerDistance(points) {
    return Math.hypot(points[0].x - points[1].x, points[0].y - points[1].y);
  }
  function beginDrag(pointerId, point) {
    dragState = { pointerId, x: point.x, y: point.y, scrollLeft: stage.scrollLeft, scrollTop: stage.scrollTop, moved: false };
  }
  function beginPinch() {
    const points = [...activePointers.values()].slice(0, 2);
    const center = pointerCenter(points);
    const rect = image.getBoundingClientRect();
    pinchState = {
      startDistance: Math.max(1, pointerDistance(points)),
      startScale: currentScale === null ? fitScale() : currentScale,
      anchor: {
        u: clamp((center.x - rect.left) / Math.max(1, rect.width), 0, 1),
        v: clamp((center.y - rect.top) / Math.max(1, rect.height), 0, 1)
      }
    };
    dragState = null;
    stage.classList.remove('is-dragging');
  }

  stage.addEventListener('pointerdown', event => {
    if (image.hidden || (event.target !== image && event.target !== stage)) return;
    if (event.pointerType === 'mouse' && event.button !== 0) return;
    activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY, type: event.pointerType });
    try { stage.setPointerCapture(event.pointerId); } catch (_) {}
    if (activePointers.size === 2) beginPinch();
    else if (activePointers.size === 1) beginDrag(event.pointerId, { x: event.clientX, y: event.clientY });
  });

  stage.addEventListener('pointermove', event => {
    if (!activePointers.has(event.pointerId)) return;
    activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY, type: event.pointerType });
    if (activePointers.size >= 2 && pinchState) {
      const points = [...activePointers.values()].slice(0, 2);
      const center = pointerCenter(points);
      const scale = pinchState.startScale * pointerDistance(points) / pinchState.startDistance;
      applyScale(scale, center, pinchState.anchor);
      clickSuppressedUntil = Date.now() + 500;
      return;
    }
    if (activePointers.size === 1 && dragState && dragState.pointerId === event.pointerId) {
      const dx = event.clientX - dragState.x;
      const dy = event.clientY - dragState.y;
      if (Math.abs(dx) > 4 || Math.abs(dy) > 4) dragState.moved = true;
      if (dragState.moved && stage.classList.contains('is-overflowing')) {
        stage.scrollLeft = dragState.scrollLeft - dx;
        stage.scrollTop = dragState.scrollTop - dy;
        stage.classList.add('is-dragging');
        clickSuppressedUntil = Date.now() + 500;
      }
    }
  });

  function finishPointer(event) {
    const wasPinching = !!pinchState;
    const previousDrag = dragState;
    activePointers.delete(event.pointerId);
    try { if (stage.hasPointerCapture(event.pointerId)) stage.releasePointerCapture(event.pointerId); } catch (_) {}
    if (wasPinching) clickSuppressedUntil = Date.now() + 500;
    if (previousDrag && previousDrag.pointerId === event.pointerId && previousDrag.moved) clickSuppressedUntil = Date.now() + 500;
    stage.classList.remove('is-dragging');
    pinchState = null; dragState = null;
    if (activePointers.size === 1) {
      const [id, point] = [...activePointers.entries()][0];
      beginDrag(id, point);
    }
  }
  stage.addEventListener('pointerup', finishPointer);
  stage.addEventListener('pointercancel', finishPointer);

  stage.addEventListener('click', event => {
    if (Date.now() < clickSuppressedUntil) {
      event.preventDefault(); event.stopPropagation(); return;
    }
    if (image.hidden) return;
    // Pointer capture can retarget the synthesized click to the stage; use its
    // coordinates against the image rectangle rather than relying on event.target.
    const rect = image.getBoundingClientRect();
    const isOverImage = event.clientX >= rect.left && event.clientX <= rect.right &&
      event.clientY >= rect.top && event.clientY <= rect.bottom;
    if (isOverImage) zoomBy(.2, { x: event.clientX, y: event.clientY });
  });

  document.addEventListener('keydown', event => {
    if (viewer.hidden) return;
    if (event.key === 'Escape') { event.preventDefault(); closeViewer(); }
    else if (event.key === '+' || event.key === '=') { event.preventDefault(); zoomBy(.2); }
    else if (event.key === '-') { event.preventDefault(); zoomBy(-.2); }
    else if (event.key === '1') { event.preventDefault(); applyScale(1, centerFocus()); }
    else if (event.key === '0') { event.preventDefault(); applyScale(null); }
    else if (event.key === 'Tab') {
      const focusable = [...viewer.querySelectorAll('button:not([disabled]), [tabindex="0"]')];
      if (!focusable.length) return;
      const first = focusable[0], last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }
  });
})();
