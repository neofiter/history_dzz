/* v16 follow-up: normalized tags, metadata chips and search filters. */
(() => {
  "use strict";
  const scriptUrl = document.currentScript?.src || location.href;
  const searchPageUrl = new URL("search.html", scriptUrl);
  const eventIndexUrl = new URL("search-index-v16.json", scriptUrl);
  const thematicDataUrl = new URL("thematic-search-data-v16.json", scriptUrl);
  const thematicManifestUrl = "https://raw.githubusercontent.com/neofiter/history_dzz/6d9d8c28d9f2bb6b20cc523089d4993ed883bd30/assets/thematic_min/manifest.csv";
  const norm = value => String(value ?? "").normalize("NFC").trim().toLocaleLowerCase("ru-RU").replace(/ё/g,"е");
  const tagNorm = value => {
    let t = norm(value).replace(/^#+/, "");
    const aliases = new Map([
      ["дистанционное-зондирование-земли","дзз"],
      ["космическая-съемка","космическая-съёмка"],
      ["космические-снимки","космическая-съёмка"]
    ]);
    t = t.replace(/[^\p{L}\p{N}_-]+/gu, "-").replace(/-+/g,"-").replace(/^-|-$/g,"");
    return "#" + (aliases.get(t) || t);
  };
  const SINGLE_CARD_TAGS = new Set(); // tags already filtered by unique imageId in the canonical search catalog
  const dedupeTags = values => [...new Set((values || []).map(tagNorm).filter(t => t.length > 1 && !SINGLE_CARD_TAGS.has(t)))];
  const searchHref = (key, value) => {
    const p = new URLSearchParams(); p.set(key, value);
    return `${searchPageUrl.pathname}?${p.toString()}`;
  };
  const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const parseCsv = (text, delimiter=";") => {
    text=String(text||"").replace(/^\uFEFF/,"");
    const rows=[];let row=[],cell="",quoted=false;
    for(let i=0;i<text.length;i++){
      const c=text[i];
      if(quoted){
        if(c==='"'&&text[i+1]==='"'){cell+='"';i++;}
        else if(c==='"')quoted=false;
        else cell+=c;
      } else {
        if(c==='"')quoted=true;
        else if(c===delimiter){row.push(cell);cell="";}
        else if(c==="\n"){row.push(cell.replace(/\r$/,""));rows.push(row);row=[];cell="";}
        else cell+=c;
      }
    }
    if(cell.length||row.length){row.push(cell.replace(/\r$/,""));rows.push(row);}
    const header=rows.shift()||[];
    return rows.filter(r=>r.some(v=>v!=="")).map(r=>Object.fromEntries(header.map((h,i)=>[h,r[i]||""])));
  };
  const excludedThematicIds = new Set(["4002811887", "6247623917"]);
  const buildThematicItems = (metaData, manifestText) => {
    const metaById=new Map((metaData.items||[]).map(x=>[String(x.imageId),x]));
    const manifest=parseCsv(manifestText,";");
    return manifest.filter(m=>!excludedThematicIds.has(String(m.image_id||""))).map(m=>{
      const id=String(m.image_id||"");
      const meta=metaById.get(id)||{};
      const title=meta.object||m.title||m.html_caption||meta.suggestedCaption||m.theme||"";
      const place=meta.place||"";
      const spacecraft=meta.spacecraft||m.spacecraft||"";
      const instrument=meta.instrument||"";
      const tags=dedupeTags(meta.hashtags||[]);
      return {kind:"thematic",id:"thematic-"+id,imageId:id,date:"",title,image:m.min_raw_url||m.big_source_url,
        originalImage:m.big_source_url||m.min_raw_url,place,object:meta.object||"",spacecraft,instrument,hashtags:tags,
        collectionSlug:m.theme_slug||"",sectionTitle:m.theme||meta.sectionTitle||"",confidence:meta.confidence||"",
        sourceBasis:meta.sourceBasis||"",bigSourceUrl:m.big_source_url||""};
    });
  };
  const chip = (label, key, value, cls="") =>
    `<a class="v16-filter-chip ${cls}" href="${searchHref(key,value)}" data-v16-filter="${key}" aria-label="Подборка: ${label}">${label}</a>`;
  const addCardMeta = (card, item) => {
    if (!card || card.dataset.v16MetaDone === "1") return;
    // Mark before inspecting/inserting so the MutationObserver cannot re-enter.
    card.dataset.v16MetaDone = "1";
    const body = card.querySelector(".event-body") || card;
    const h = body.querySelector("h3");
    if (!h) return;

    // Calendar and collection cards already render these fields in their own
    // .image-meta / .geo-tags markup. Add only a field that is genuinely absent.
    const equipmentRows = [...body.querySelectorAll(".image-equipment, .v16-card-meta div")]
      .map(node => String(node.textContent || "").trim());
    const hasPlace = !!body.querySelector(".image-place, .v16-place, [data-v16-field='place']");
    const hasSpacecraft = equipmentRows.some(value => /Аппарат\s*:/i.test(value));
    const hasInstrument = equipmentRows.some(value => /Аппаратура\s*:/i.test(value));
    const hasHashtags = !!body.querySelector(".geo-tags, .v16-hashtags");

    const lines = [];
    if (!hasPlace && item.place)
      lines.push(`<div class="v16-place">${escapeHtml(item.place)}</div>`);
    if (!hasSpacecraft && item.spacecraft)
      lines.push(`<div>Аппарат: ${chip(escapeHtml(item.spacecraft),"spacecraft",item.spacecraft)}</div>`);
    if (!hasInstrument && item.instrument && !/^(не указана|не указано)$/i.test(item.instrument))
      lines.push(`<div>Аппаратура: ${chip(escapeHtml(item.instrument),"instrument",item.instrument)}</div>`);
    if (!hasHashtags && item.hashtags?.length)
      lines.push(`<div class="v16-hashtags">${dedupeTags(item.hashtags).map(t=>chip(escapeHtml(t),"hashtag",t,"tag")).join(" ")}</div>`);

    if (!lines.length) return;
    const meta = document.createElement("div");
    meta.className = "v16-card-meta";
    meta.innerHTML = lines.join("");
    h.insertAdjacentElement("afterend", meta);
  };
  const style=document.createElement("style");
  style.textContent=`.v16-card-meta{display:grid;gap:6px;margin:12px 0 0;font:12px/1.45 Arial,sans-serif;color:#c7c3df}.v16-place{font-size:13px;color:#d9d4f1}.v16-filter-chip{color:#d8c6ff;text-decoration:underline;text-underline-offset:3px;cursor:pointer}.v16-filter-chip:hover{color:#fff}.v16-hashtags{display:flex;flex-wrap:wrap;gap:5px;margin-top:3px}.v16-filter-chip.tag{font-size:11px;border:1px solid #6c5e98;border-radius:999px;padding:3px 8px;text-decoration:none}`;
  document.head.append(style);
  Promise.all([fetch(eventIndexUrl.href).then(r=>r.json()),fetch(thematicDataUrl.href).then(r=>r.json()),fetch(thematicManifestUrl.href).then(r=>r.ok?r.text():"").catch(()=> "")])
  .then(([eventData,themeData,manifestText])=>{
    const all=[...(eventData.items||[]),...(manifestText?buildThematicItems(themeData,manifestText):[])];
    const byId=new Map(all.map(x=>[x.id,x]));
    const byImageId=new Map(all.filter(x=>x.imageId).map(x=>[String(x.imageId),x]));
    const getItem=card=>{
      const eventItem=byId.get(card.dataset.eventId);if(eventItem)return eventItem;
      const id=card.dataset.imageId||(card.querySelector("img")?.src||"").match(/(\d{10})(?:\.jpg|$)/)?.[1];
      return id?byImageId.get(String(id)):null;
    };
    const enhance=root=>root.querySelectorAll?.(".event-card").forEach(card=>{const item=getItem(card);if(item)addCardMeta(card,item);});
    enhance(document);
    const observer=new MutationObserver(records=>records.forEach(r=>r.addedNodes.forEach(n=>{
      if(n.nodeType!==1)return;
      if(n.matches?.(".event-card")){const item=getItem(n);if(item)addCardMeta(n,item);}
      enhance(n);
    })));
    observer.observe(document.body,{childList:true,subtree:true});
  }).catch(()=>{});
})();
