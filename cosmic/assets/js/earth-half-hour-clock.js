(() => {
  const root = 'https://raw.githubusercontent.com/neofiter/history_dzz/release/site-v16.5-earth-half-hourly/assets/earth/half-hour/';
  const overlay = document.createElement('div');
  overlay.id = 'earth-clock-overlay';
  overlay.setAttribute('aria-hidden', 'true');
  const img = document.createElement('img');
  img.alt = ''; img.decoding = 'async'; img.draggable = false;
  overlay.appendChild(img);
  const css = document.createElement('style');
  css.textContent = `#earth-clock-overlay{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none;z-index:0;overflow:hidden}#earth-clock-overlay img{display:block;width:auto;height:auto;max-width:min(60vw,720px);max-height:60vh;object-fit:contain;opacity:1}body{isolation:isolate}body>*:not(#earth-clock-overlay){position:relative;z-index:1}@media(max-width:600px){#earth-clock-overlay img{max-width:60vw;max-height:60vh}}`;
  document.head.appendChild(css);
  const attach = () => { if (!overlay.isConnected) document.body.prepend(overlay); };
  const update = () => {
    attach();
    const now = new Date();
    const minute = now.getMinutes() < 30 ? '00' : '30';
    const hhmm = String(now.getHours()).padStart(2,'0') + minute;
    if (img.dataset.frame !== hhmm) {
      img.dataset.frame = hhmm;
      img.src = root + hhmm + '.png';
    }
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', update, {once:true}); else update();
  setInterval(update, 15000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) update(); });
  window.addEventListener('pageshow', update);
})();
