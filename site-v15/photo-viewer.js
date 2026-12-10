/* Full-screen BIG image viewer. The card thumbnail stays unchanged. */
(() => {
  'use strict';

  if (window.__historyDzzPhotoViewerReady) return;
  window.__historyDzzPhotoViewerReady = true;

  const viewer = document.createElement('div');
  viewer.className = 'photo-viewer';
  viewer.hidden = true;
  viewer.setAttribute('aria-hidden', 'true');
  viewer.innerHTML = `
    <section class="photo-viewer__dialog" role="dialog" aria-modal="true" aria-label="Просмотр спутникового изображения" tabindex="-1">
      <div class="photo-viewer__toolbar" role="toolbar" aria-label="Управление масштабом изображения">
        <span class="photo-viewer__status" aria-live="polite">Подготовка изображения</span>
        <button class="photo-viewer__button" type="button" data-viewer-action="minus" aria-label="Уменьшить изображение" title="Уменьшить (−)">−</button>
        <button class="photo-viewer__button" type="button" data-viewer-action="actual" aria-label="Показать масштаб 100 процентов" title="Масштаб 100%">100%</button>
        <button class="photo-viewer__button" type="button" data-viewer-action="plus" aria-label="Увеличить изображение" title="Увеличить (+)">+</button>
        <button class="photo-viewer__button" type="button" data-viewer-action="fit" aria-label="Вписать изображение в экран" title="Вписать в экран (0)">Вписать</button>
        <button class="photo-viewer__button photo-viewer__button--close" type="button" data-viewer-action="close" aria-label="Закрыть просмотр" title="Закрыть (Esc)">×</button>
      </div>
      <div class="photo-viewer__stage" tabindex="0" role="group" aria-label="Изображение. При масштабе 1:1 используйте прокрутку для перемещения по снимку">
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

  function applyScale(value) {
    if (!image.naturalWidth) return;
    currentScale = value;
    if (value === null) {
      stage.classList.remove('is-scaled', 'is-overflowing');
      image.style.width = '';
      image.style.height = '';
    } else {
      const safeScale = Math.min(1, Math.max(.15, value));
      currentScale = safeScale;
      const targetWidth = Math.round(image.naturalWidth * safeScale);
      const targetHeight = Math.round(image.naturalHeight * safeScale);
      stage.classList.add('is-scaled');
      stage.classList.toggle('is-overflowing', targetWidth > stage.clientWidth || targetHeight > stage.clientHeight);
      image.style.width = `${targetWidth}px`;
      image.style.height = 'auto';
      stage.scrollTop = 0;
      stage.scrollLeft = 0;
    }
    updateStatus();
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
    caption.textContent = title || 'Оригинальное спутниковое изображение';
    image.alt = title || 'Оригинальное спутниковое изображение';
    image.style.width = '';
    image.style.height = '';
    stage.classList.remove('is-scaled');
    stage.scrollTop = 0;
    stage.scrollLeft = 0;
    setLoading();
    viewer.hidden = false;
    viewer.setAttribute('aria-hidden', 'false');
    document.documentElement.classList.add('photo-viewer-open');
    document.body.classList.add('photo-viewer-open');
    closeButton.focus({preventScroll:true});
    image.onload = () => {
      if (currentUrl !== url) return;
      loading.hidden = true;
      error.hidden = true;
      image.hidden = false;
      applyScale(null);
    };
    image.onerror = () => {
      if (currentUrl !== url) return;
      loading.hidden = true;
      image.hidden = true;
      error.hidden = false;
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
    image.onload = null;
    image.onerror = null;
    image.removeAttribute('src');
    image.hidden = true;
    if (previousFocus && previousFocus.isConnected) previousFocus.focus({preventScroll:true});
    window.scrollTo(0, previousScrollY);
  }

  function zoomBy(delta) {
    if (!image.naturalWidth || image.hidden) return;
    const base = currentScale === null ? fitScale() : currentScale;
    applyScale(base + delta);
  }

  document.addEventListener('click', event => {
    const link = event.target.closest('a.image-original, a.item-image, .item-meta a[href*="/big/"]');
    if (!link) return;
    const card = link.closest('.event-card, .item');
    if (!card) return;
    event.preventDefault();
    const title = card?.querySelector('.event-body h3, .item-caption h2')?.textContent?.trim() || link.querySelector('img')?.alt || '';
    openViewer(link.href, title, link);
  });

  viewer.addEventListener('click', event => {
    if (event.target === viewer) closeViewer();
    const button = event.target.closest('[data-viewer-action]');
    if (!button) return;
    switch (button.dataset.viewerAction) {
      case 'close': closeViewer(); break;
      case 'fit': applyScale(null); break;
      case 'actual': applyScale(1); break;
      case 'plus': zoomBy(.15); break;
      case 'minus': zoomBy(-.15); break;
    }
  });

  stage.addEventListener('click', event => {
    if (event.target === image && !image.hidden) zoomBy(.15);
  });

  document.addEventListener('keydown', event => {
    if (viewer.hidden) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      closeViewer();
    } else if (event.key === '+' || event.key === '=') {
      event.preventDefault();
      zoomBy(.15);
    } else if (event.key === '-') {
      event.preventDefault();
      zoomBy(-.15);
    } else if (event.key === '1') {
      event.preventDefault();
      applyScale(1);
    } else if (event.key === '0') {
      event.preventDefault();
      applyScale(null);
    } else if (event.key === 'Tab') {
      const focusable = [...viewer.querySelectorAll('button:not([disabled]), [tabindex="0"]')];
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault(); first.focus();
      }
    }
  });
})()
