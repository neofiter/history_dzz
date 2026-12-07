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
        <button class="photo-viewer__button" type="button" data-viewer-action="actual" aria-label="Показать в реальном размере 1 к 1" title="Реальный размер (1:1)">1:1</button>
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
  }

  function applyScale(value) {
    if (!image.naturalWidth) return;
    currentScale = value;
    if (value === null) {
      stage.classList.remove('is-scaled', 'is-overflowing');
      image.style.width = '';
      image.style.height = '';
    } else {
      const safeScale = Math.min(4, Math.max(.25, value));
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
      case 'plus': zoomBy(.25); break;
      case 'minus': zoomBy(-.25); break;
    }
  });

  stage.addEventListener('dblclick', () => {
    if (!image.naturalWidth || image.hidden) return;
    applyScale(currentScale === 1 ? null : 1);
  });

  document.addEventListener('keydown', event => {
    if (viewer.hidden) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      closeViewer();
    } else if (event.key === '+' || event.key === '=') {
      event.preventDefault();
      zoomBy(.25);
    } else if (event.key === '-') {
      event.preventDefault();
      zoomBy(-.25);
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
})();




README.txt
ИСТОРИЯ В КОСМОСНИМКАХ — ТЕСТОВАЯ СБОРКА v11

Главная точка входа: index.html в корне архива. Это главная COSMIC ATLAS,
основанная на cosmic/index.html и подготовленная для размещения в корне GitHub-репозитория.
Три варианта оформления: ORBITAL, COSMIC ATLAS, РОСКОСМОС / EDITORIAL.
Сравнение: comparison.html.

Состав тестового набора: ноябрь и декабрь 2026 года. Из 167 исходных календарных
событий оставлено 165: 83 за ноябрь и 82 за декабрь. Исключены события 9 и 16 ноября,
для которых по результатам аудита не подтверждён ни один файл изображения.
Из оставшихся событий 163 имеют подтверждённые варианты min/big, ещё 2 — только big.

Загрузка изображений:
- в обычной карточке загружается только миниатюра min;
- оригинал big не запрашивается при открытии страницы и открывается только по нажатию
  на изображение или ссылку;
- для двух событий, у которых подтверждён только big, карточка использует этот файл;
- при ошибке загрузки изображения карточка удаляется, календарные точки и счётчики
  пересчитываются;
- автономные страницы аудита изображений отделены от пользовательских страниц сайта.

Карточки содержат исходные дату и название события, изображение и ссылку на оригинал.
Строки «Место съёмки» и «Съёмочный аппарат», а также служебные замечания о метаданных
в карточках не отображаются. Метаданные сохранены в данных/CSV для отдельного аудита.

Год интерфейса определяется по Europe/Moscow. Для QA поддерживается параметр ?year=2028
(допустимый диапазон 2026–2100); параметр сохраняется при переходах между месяцами.
Сетка февраля учитывает 29 февраля в високосные годы. Пять повторяющихся записей
29 февраля оставлены кандидатами без изображений и не показываются карточками.

Важно: актуализация года не означает автоматического получения новых событий из Google
Calendar. Для включения новых событий требуется обновить набор данных при следующей сборке.

Для GitHub Pages: распаковать содержимое архива непосредственно в корень репозитория,
не загружать верхнюю папку целиком. В настройках Pages выбрать публикацию из ветки main,
каталог /(root). Корневой index.html — точка входа.




BUILD_REPORT_v11.txt
СБОРКА v11 — ТЕСТОВАЯ ВЕРСИЯ

Основа визуального оформления: комплект v8 (ORBITAL, COSMIC ATLAS, РОСКОСМОС / EDITORIAL).
Применены последующие правила: min-only в карточке, big по клику, исключение двух событий
без подтверждённых иллюстраций, динамический год Europe/Moscow, високосный февраль,
однократный нейтральный блик только при наведении, удаление метаданных из карточек.

165 событий: ноябрь — 83, декабрь — 82. Исключены 9 и 16 ноября.
163 события имеют подтверждённую пару min/big; 2 события — только big.
Корневая главная index.html восстановлена на основе cosmic/index.html.

Автоматизированные проверки после сборки: 131/131 успешно; проверены 43 HTML-файла и 44 таблицы стилей; неразрешённых внутренних ссылок и ошибок синтаксиса JavaScript/CSS нет. Главный слайдер также очищен от фильтров, масштабирования, изменения прозрачности и переходов самого изображения. Полноценный браузерный smoke-test не выполнен:
Chromium блокирует переходы и на localhost, и на file:// ошибкой ERR_BLOCKED_BY_ADMINISTRATOR.
Это ограничение среды проверки, а не утверждение о доступности сайта после публикации.

ДОПОЛНЕНИЕ К ТЕСТОВОЙ СБОРКЕ — ПОЛНОЭКРАННЫЙ ПРОСМОТР BIG

Добавлено тестовое изменение PHOTO VIEWER во все 36 месячных страниц трёх оформлений.
Нажатие на миниатюру открывает оригинал BIG в тёмном полупрозрачном полноэкранном просмотрщике.
По умолчанию BIG адаптирован к размеру экрана; кнопка 1:1 показывает исходные пиксельные размеры.
Также доступны +/−, «Вписать», закрытие по Esc и клику по фону, а при 1:1 — прокрутка крупного снимка.

Проверки дополнения:
- 36 месячных страниц имеют ссылки на общие photo-viewer.css и photo-viewer.js.
- 165/165 событий имеют originalImage; все эти URL указывают на /big/.
- Node.js syntax check: 36/36 встроенных JS-блоков и общий photo-viewer.js прошли.
- CSS parse: 36/36 встроенных стилей и общий photo-viewer.css прошли.
- Синтетический браузерный smoke-test просмотрщика: пройден.
- Полный браузерный smoke-test реальных HTML-страниц не выполнен: Chromium блокирует file://; реальные внешние URL отдельно не тестировались.

Архив с изменениями является отдельной тестовой сборкой; исходный v11 и полный релиз v13 сохранены без изменений.




GITHUB_PAGES_README.txt
GITHUB PAGES — ТЕСТОВАЯ СБОРКА v11

1. Распакуйте архив.
2. Загрузите именно СОДЕРЖИМОЕ архива в корень репозитория, где должны оказаться
   index.html, comparison.html, cosmic/, orbital/ и roscosmos/.
   Не создавайте дополнительную вложенную папку istoriya_v_kosmosnimkakh_v4/.
3. В Settings → Pages выберите Deploy from a branch → main → /(root).
4. Главная index.html использует COSMIC ATLAS; ссылки на три варианта доступны через
   comparison.html и навигацию.
5. При QA можно добавлять ?year=2028 к корневой странице или месячной странице.
   Параметр переносится при переходах между месяцами.