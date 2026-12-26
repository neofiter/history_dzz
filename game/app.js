'use strict';
const $=id=>document.getElementById(id);
let DATA=[],players=[],level=1,deck=[],idx=0,turn=0,scores=[],round=0,totalRounds=3,roundData=[],roundChecked=false,roundDone=false,usedCardIds=new Set();
const SAVE_KEY='vzglyad-game-save-v08';
const DUEL_ANSWERS=window.VZGLYAD_DUEL_ANSWERS||{};
const norm=s=>String(s||'').toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/[^а-яa-z0-9]+/g,' ').trim().replace(/\s+/g,' ');
function editDistance(a,b){const d=Array.from({length:a.length+1},(_,i)=>[i]);for(let j=1;j<=b.length;j++)d[0][j]=j;for(let i=1;i<=a.length;i++)for(let j=1;j<=b.length;j++)d[i][j]=Math.min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]===b[j-1]?0:1));return d[a.length][b.length]}
function duelAnswerFor(card){const key=String(card.id)==='extra-110'?110:Number(card.id);return DUEL_ANSWERS[key]||card.answer||''}
function soloExpectedAnswer(card,kind=soloKind){return kind==='questions'?String(card.answer||''):duelAnswerFor(card)}
const GENERIC_PLACE_WORDS=new Set(['г','город','городе','пгт','поселок','посёлок','поселка','посёлка','село','деревня','о','остров','острова','гора','горы','гор','сопка','вулкан','река','реки','озеро','озера','озёра','море','моря','полуостров','архипелаг','пустыня','бухта','залив','пролив','мыс','дельта','долина','дол','парк','мост','вокзал','крепость','цитадель','университет','фонтан','космодром','столица','республика','область','планета','полушарие','водопад','канал','хребет','плато','ледник','водохранилище','усадьба','дом','дворец','замок','сад','храм','церковь','собор','монастырь','заповедник','станция','аэропорт','порт','площадь','театр','музей','комплекс','стадион','гавань','риф','лагуна','ущелье','котловина']);
function stripGenericPlaceWords(value){const words=norm(value).split(' ').filter(Boolean);while(words.length>1&&(GENERIC_PLACE_WORDS.has(words[0])||GENERIC_PLACE_WORDS.has(words[words.length-1]))){if(words.length>1&&GENERIC_PLACE_WORDS.has(words[0]))words.shift();if(words.length>1&&GENERIC_PLACE_WORDS.has(words[words.length-1]))words.pop()}return words.join(' ')}
function answerPhrases(value){const result=[];String(value||'').split(/[;,/]+/).forEach(part=>{if(!part.trim())return;const aliases=[...part.matchAll(/\(([^()]*)\)/g)];result.push(stripGenericPlaceWords(part.replace(/\([^()]*\)/g,' ')));aliases.forEach(m=>result.push(stripGenericPlaceWords(m[1])))});return [...new Set(result.filter(Boolean))]}
function wordMatches(a,b){if(a===b)return true;const endings=['ами','ями','ого','ему','ому','ыми','ими','ая','яя','ое','ее','ый','ий','ой','ые','ие','ых','их','ом','ем','ам','ям','ах','ях','а','я','ы','и','у','ю','е'];const stems=w=>[w,...endings.filter(s=>w.length-s.length>=4&&w.endsWith(s)).map(s=>w.slice(0,-s.length))];const bs=new Set(stems(b));if(stems(a).some(s=>bs.has(s)))return true;return a.length>=6&&b.length>=6&&editDistance(a,b)<=1}
function samePlacePhrase(a,b){if(a===b)return true;const x=a.split(' '),y=b.split(' ');return x.length===y.length&&x.every((w,i)=>wordMatches(w,y[i]))}
function answerMatches(input,expected){const a=answerPhrases(input),b=answerPhrases(expected);return !!a.length&&!!b.length&&a.some(x=>b.some(y=>samePlacePhrase(x,y)))}

function shuffle(a){a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function show(id){$(id).classList.remove('hidden')}function hide(id){$(id).classList.add('hidden')}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function scoreHTML(){return players.map((p,i)=>`<div class="score"><b>${esc(p)}</b>: ${scores[i]} ${level===1?'карт.':'очк.'}</div>`).join('')}
let fitRaf=0;
let soloDeck=[],soloIndex=0,soloScore=0,soloErrors=[],soloSeconds=40,soloTotalSeconds=600,soloTimerId=null,soloStarted=false,soloRecord=0,soloAdvanceTimeout=null,soloInputLocked=false,soloFinished=false,soloKind='photos';
const SOLO_RECORDS_KEY='vzglyad-solo-records-v1',SOLO_LAST_NAME_KEY='vzglyad-solo-last-name';
const SOLO_SAVE_KEY='vzglyad-solo-active-v1';
let soloDeadline=0,soloQuestionDeadline=0;
const GAME_API='https://history-dzz-game-api.neofiter.workers.dev';
const DEVICE_ID_KEY='vzglyad-device-id-v1';
let soloCloudReady=false,soloCloudName='';
function getDeviceId(){
 try{let id=localStorage.getItem(DEVICE_ID_KEY);if(id&&/^[0-9a-f-]{36}$/i.test(id))return id;
 if(crypto.randomUUID)id=crypto.randomUUID();else{const b=new Uint8Array(16);crypto.getRandomValues(b);b[6]=(b[6]&15)|64;b[8]=(b[8]&63)|128;const h=[...b].map(x=>x.toString(16).padStart(2,'0')).join('');id=h.slice(0,8)+'-'+h.slice(8,12)+'-'+h.slice(12,16)+'-'+h.slice(16,20)+'-'+h.slice(20)}
 localStorage.setItem(DEVICE_ID_KEY,id);return id}catch(e){return ''}
}
async function gameApi(path,options={}){
 const response=await fetch(GAME_API+path,{...options,headers:{'content-type':'application/json',...(options.headers||{})},cache:'no-store'});
 let data={};try{data=await response.json()}catch(e){}if(!response.ok)throw new Error(data.error||('Ошибка сервера: '+response.status));return data;
}
function setSoloCloudStatus(message){const el=$('soloCloudStatus');if(el)el.textContent=message}
async function registerSoloPlayer(name){const deviceId=getDeviceId();if(!deviceId)throw new Error('Не удалось создать идентификатор этого браузера.');const result=await gameApi('/api/register',{method:'POST',body:JSON.stringify({deviceId,name})});soloCloudReady=true;soloCloudName=result.name;return result}
async function loadRemoteSoloRecord(kind){if(!soloCloudReady)return 0;const data=await gameApi('/api/player?deviceId='+encodeURIComponent(getDeviceId()));if(data.player?.name){soloCloudName=data.player.name;$('p1').value=soloCloudName}const row=(data.scores||[]).find(x=>x.mode===kind);return Number(row?.bestScore)||0}
async function sendSoloAchievement(name,kind,score){return gameApi('/api/submit',{method:'POST',body:JSON.stringify({deviceId:getDeviceId(),name,mode:kind,score})})}

function getSoloRecords(){try{return JSON.parse(localStorage.getItem(SOLO_RECORDS_KEY)||'{}')}catch(e){return {}}}
function soloRecordKey(name,kind){return (kind==='questions'?'questions:':'photos:')+(norm(name)||'игрок')}
function saveSoloRecord(name,score,kind=soloKind){const clean=String(name||'Игрок').trim()||'Игрок',key=soloRecordKey(clean,kind);try{localStorage.setItem(SOLO_LAST_NAME_KEY,clean);const records=getSoloRecords(),old=records[key]||{name:clean,record:0};records[key]={name:clean,record:Math.max(Number(old.record)||0,Number(score)||0)};localStorage.setItem(SOLO_RECORDS_KEY,JSON.stringify(records));return records[key]}catch(e){console.warn('Не удалось сохранить личный рекорд',e);return {name:clean,record:Number(score)||0}}}
function stopSoloTimer(){if(soloTimerId){clearInterval(soloTimerId);soloTimerId=null}}
function formatSoloTime(value){const n=Math.max(0,Number(value)||0),m=String(Math.floor(n/60)).padStart(2,'0'),s=String(n%60).padStart(2,'0');return m+':'+s}
function updateSoloTimer(){
 $('soloTimer').textContent=formatSoloTime(soloSeconds);
 const total=$('soloTotalTimer');if(total)total.textContent=formatSoloTime(soloTotalSeconds);
 const current=$('soloTimer').closest('.solo-timer-current');
 if(current)current.classList.toggle('is-low-time',soloSeconds<=10);
}
function updateSoloProgress(){ $('soloProgress').textContent='Верных: '+soloScore+' · Рекорд: '+soloRecord+' · '+Math.min(soloIndex+1,soloDeck.length)+'/'+soloDeck.length; }
function clearSoloSavedGame(){try{localStorage.removeItem(SOLO_SAVE_KEY)}catch(e){}}
function saveSoloState(){
 if(!soloStarted||soloFinished||!soloDeck.length||!soloDeadline||!soloQuestionDeadline)return;
 try{
  const state={v:2,kind:soloKind,deck:soloDeck.map(c=>c.id),index:soloIndex,score:soloScore,errors:soloErrors,totalDeadline:soloDeadline,questionDeadline:soloQuestionDeadline,name:$('p1').value.trim()||'Игрок',answer:$('soloAnswer').value||'',savedAt:Date.now()};
  localStorage.setItem(SOLO_SAVE_KEY,JSON.stringify(state));
 }catch(e){console.warn('Не удалось сохранить одиночную партию',e)}
}
function startSoloTimer(){
 stopSoloTimer();
 const tick=()=>{
  const now=Date.now();
  soloTotalSeconds=Math.max(0,Math.ceil((soloDeadline-now)/1000));
  soloSeconds=Math.max(0,Math.ceil((soloQuestionDeadline-now)/1000));
  updateSoloTimer();
  if(soloTotalSeconds<=0){if(!soloInputLocked)finishSolo();return}
  if(soloSeconds<=0){submitSolo(true);return}
  saveSoloState();
 };
 tick();
 if(soloStarted&&!soloFinished)soloTimerId=setInterval(tick,1000);
}
function soloNext(preserveAnswer='',keepQuestionDeadline=false){
 if(!soloStarted||soloFinished)return;
 if(Date.now()>=soloDeadline||soloIndex>=soloDeck.length){finishSolo();return}
 if(!keepQuestionDeadline||!soloQuestionDeadline)soloQuestionDeadline=Math.min(Date.now()+40000,soloDeadline);
 soloSeconds=Math.max(0,Math.ceil((soloQuestionDeadline-Date.now())/1000));
 soloTotalSeconds=Math.max(0,Math.ceil((soloDeadline-Date.now())/1000));
 soloInputLocked=false;$('soloAnswer').disabled=false;$('soloSubmit').disabled=false;$('soloSkip').disabled=false;
 const c=soloDeck[soloIndex];
 const cardId=String(c.id).padStart(3,'0');
 const imageSrc=soloKind==='questions'?(c.face||('cards/'+cardId+'.webp')):c.photo;
 const image=$('soloFace');image.onload=scheduleAdaptiveFit;
 if(!imageSrc){image.removeAttribute('src');console.error('Не найден файл изображения карточки',c.id,soloKind)}
 else image.src=imageSrc;
 image.alt=soloKind==='questions'?'Полная карточка с вопросом '+(c.id??soloIndex+1):'Спутниковый снимок '+(c.id??soloIndex+1);
 image.style.objectFit='contain';image.style.width='auto';image.style.height='auto';
 $('soloAnswer').value=preserveAnswer;
 updateSoloProgress();updateSoloTimer();
 $('soloFeedback').textContent='';$('soloFeedback').classList.remove('solo-feedback-correct','solo-feedback-incorrect');
 saveSoloState();scheduleAdaptiveFit();
}
function submitSolo(skipped=false){
 if(!soloStarted||soloFinished||soloInputLocked)return;
 const now=Date.now();
 if(now>=soloDeadline){finishSolo();return}
 const timedOut=now>=soloQuestionDeadline;
 const countedAsSkip=!!skipped||timedOut;
 const c=soloDeck[soloIndex];if(!c){finishSolo();return}
 soloInputLocked=true;$('soloAnswer').disabled=true;$('soloSubmit').disabled=true;$('soloSkip').disabled=true;
 const answer=countedAsSkip?'':$('soloAnswer').value.trim(),expected=soloExpectedAnswer(c,soloKind),ok=!countedAsSkip&&answerMatches(answer,expected);
 $('soloAnswer').value='';
 if(ok)soloScore++;else soloErrors.push({id:c.id,answer:answer||'—',expected,photo:soloKind==='questions'?(c.face||('cards/'+String(c.id).padStart(3,'0')+'.webp')):c.photo,skipped:countedAsSkip});
 soloIndex++;
 const feedback=$('soloFeedback');
 feedback.classList.remove('solo-feedback-correct','solo-feedback-incorrect');
 feedback.classList.add(ok?'solo-feedback-correct':'solo-feedback-incorrect');
 feedback.textContent=ok?'Верно!':(countedAsSkip?(timedOut?'Время на ответ истекло. Неверно. Правильный ответ: ':'Пропущено. Неверно. Правильный ответ: '):'Неверно. Правильный ответ: ')+expected;
 soloQuestionDeadline=Math.min(Date.now()+40000,soloDeadline);
 soloSeconds=Math.max(0,Math.ceil((soloQuestionDeadline-Date.now())/1000));
 soloTotalSeconds=Math.max(0,Math.ceil((soloDeadline-Date.now())/1000));
 updateSoloTimer();saveSoloState();
 if(soloAdvanceTimeout)clearTimeout(soloAdvanceTimeout);
 soloAdvanceTimeout=setTimeout(()=>{soloAdvanceTimeout=null;if(soloIndex>=soloDeck.length||Date.now()>=soloDeadline){finishSolo();return}soloNext('',true)},2000);
}
function finishSolo(){
 if(soloFinished)return;soloFinished=true;stopSoloTimer();clearSoloSavedGame();soloDeadline=0;soloQuestionDeadline=0;soloSeconds=0;soloTotalSeconds=0;
 if(soloAdvanceTimeout){clearTimeout(soloAdvanceTimeout);soloAdvanceTimeout=null}
 soloStarted=false;$('soloAnswer').disabled=true;$('soloSubmit').disabled=true;$('soloSkip').disabled=true;
 const name=$('p1').value.trim()||'Игрок',record=saveSoloRecord(name,soloScore,soloKind);
 hide('solo');hide('game');document.querySelector('.site-frame').classList.remove('is-game-active','is-level1','is-level2');
 show('finish');$('soloReview').classList.remove('hidden');
 $('finalText').innerHTML='<div class="scores"><div class="score"><b>'+esc(name)+'</b>: '+soloScore+' правильных ответов</div><div class="score">Ваш рекорд: '+record.record+'</div></div><p class="hint" id="soloSaveStatus">'+(soloCloudReady?'Отправляем результат в общую таблицу…':'Результат сохранён только в этом браузере.')+'</p>';
 if(soloErrors.length){$('soloReview').innerHTML='<h3>Разбор ошибок</h3>'+soloErrors.map(x=>'<div class="solo-error"><img src="'+esc(x.photo)+'" alt="Карточка '+esc(x.id)+'"><div><small>Карточка '+esc(x.id)+'</small><p>'+(x.skipped?'Пропуск':'Ваш ответ: '+esc(x.answer))+'</p><strong>Правильно: '+esc(x.expected)+'</strong></div></div>').join('')}
 else $('soloReview').innerHTML='<h3>Отлично! Ошибок нет.</h3>';
 if(soloCloudReady){sendSoloAchievement(name,soloKind,soloScore).then(saved=>{const best=Math.max(Number(saved.bestScore)||0,record.record);saveSoloRecord(name,best,soloKind);const status=$('soloSaveStatus');if(status)status.textContent='Достижение сохранено на сервере. Общий рекорд: '+best+'.'}).catch(error=>{const status=$('soloSaveStatus');if(status)status.textContent='Не удалось передать результат в общую таблицу: '+error.message+'. Локальная копия сохранена.';});}
}
function scheduleAdaptiveFit(){if(fitRaf)return;fitRaf=requestAnimationFrame(()=>{fitRaf=0;if(level===1)fitLevel1Card();else if(level===2)fitDuelTable();else if(soloStarted)fitSoloCard()})}
function fitLevel1Card(){
 const face=$('face'),frame=document.querySelector('.site-frame'),box=document.querySelector('.cardbox');
 if(!face||!box||!frame.classList.contains('is-level1')||$('level1').classList.contains('hidden')||!face.complete||!face.naturalWidth)return;
 face.style.setProperty('--l1-image-max-height','none');
 const imgRect=face.getBoundingClientRect(),scoreRect=$('score1').getBoundingClientRect();
 const viewport=window.visualViewport,viewportTop=viewport?viewport.offsetTop:0,viewportBottom=viewportTop+(viewport?viewport.height:window.innerHeight);
 const tail=Math.max(0,scoreRect.bottom-imgRect.bottom);
 const margin=10;
 const maxHeight=Math.min(550,Math.max(72,Math.floor(viewportBottom-imgRect.top-tail-margin)));
 face.style.setProperty('--l1-image-max-height',maxHeight+'px');
}
function fitSoloCard(){
 const face=$('soloFace'),box=$('soloCardbox'),frame=document.querySelector('.site-frame'),actions=$('soloActions');
 if(!face||!box||!actions||!soloStarted||$('solo').classList.contains('hidden')||!face.complete||!face.naturalWidth)return;
 face.style.setProperty('--solo-image-max-height','none');
 const imgRect=face.getBoundingClientRect(),actionRect=actions.getBoundingClientRect();
 const viewport=window.visualViewport,viewportTop=viewport?viewport.offsetTop:0,viewportBottom=viewportTop+(viewport?viewport.height:window.innerHeight);
 const tail=Math.max(0,actionRect.bottom-imgRect.bottom),margin=10;
 const maxHeight=Math.min(550,Math.max(72,Math.floor(viewportBottom-imgRect.top-tail-margin)));
 face.style.setProperty('--solo-image-max-height',maxHeight+'px');
}
function fitDuelTable(){
 const grid=document.querySelector('.duel-grid'),actions=document.querySelector('.round-actions');
 if(!grid||!actions||$('level2').classList.contains('hidden'))return;
 const rect=grid.getBoundingClientRect(),actionRect=actions.getBoundingClientRect();
 const viewport=window.visualViewport,viewportTop=viewport?viewport.offsetTop:0,viewportBottom=viewportTop+(viewport?viewport.height:window.innerHeight);
 let after=actionRect.height;
 const result=$('roundResult'),next=$('nextRoundBox');
 if(!result.classList.contains('hidden'))after+=result.getBoundingClientRect().height+5;
 if(!next.classList.contains('hidden'))after+=next.getBoundingClientRect().height+5;
 const cs=getComputedStyle(grid),gap=parseFloat(cs.rowGap)||4;
 const heading=grid.querySelector('.duel-heading'),headingH=heading?heading.getBoundingClientRect().height:22;
 const free=viewportBottom-rect.top-after-12-headingH-gap*5;
 const mobile=window.matchMedia('(max-width: 650px)').matches;
 const rowHeight=Math.max(mobile?170:300,Math.floor(free/5));
 grid.style.setProperty('--duel-row-height',rowHeight+'px');
 grid.style.setProperty('--duel-photo-height',rowHeight+'px');
}
function persistGame(){if(level===3||level===4)return;try{if($('setup').classList.contains('hidden')===false&&$('game').classList.contains('hidden')){localStorage.removeItem(SAVE_KEY);return}const inputs=Array.from($('chains').querySelectorAll('.answer-input')).map(x=>({p:x.dataset.player,i:x.dataset.card,value:x.value,disabled:x.disabled}));const state={v:8,level,players,scores,deck:deck.map(c=>c.id),idx,turn,round,totalRounds,roundData:roundData.map(g=>({cards:g.cards.map(c=>({id:c.id,grade:c.grade,manual:!!c.manual}))})),roundChecked,roundDone,answerShown:!$('answer').classList.contains('hidden'),inputs,phase:!$('game').classList.contains('hidden')?'game':!$('finish').classList.contains('hidden')?'finish':'setup',savedAt:Date.now()};localStorage.setItem(SAVE_KEY,JSON.stringify(state))}catch(e){console.warn('Не удалось сохранить прогресс',e)}}
function restoreGame(){try{const raw=localStorage.getItem(SAVE_KEY);if(!raw)return false;const st=JSON.parse(raw);if(st.level===3||st.level===4){localStorage.removeItem(SAVE_KEY);return false}if(st.v!==8||!Array.isArray(st.deck)||!Array.isArray(st.players)||!Array.isArray(st.scores))return false;const byId=new Map(DATA.map(c=>[String(c.id),c]));players=st.players;scores=st.scores;level=st.level;deck=st.deck.map(id=>byId.get(String(id))).filter(Boolean);idx=st.idx||0;turn=st.turn||0;round=st.round||0;totalRounds=st.totalRounds||3;roundData=(st.roundData||[]).map(g=>({cards:g.cards.map(x=>({...byId.get(String(x.id)),grade:x.grade,manual:x.manual}))}));roundChecked=!!st.roundChecked;roundDone=!!st.roundDone;const frame=document.querySelector('.site-frame');hide('setup');show('game');hide('finish');frame.classList.add('is-game-active');frame.classList.toggle('is-level1',level===1);frame.classList.toggle('is-level2',level===2);$('modeLabel').textContent=level===1?'Вопросы по карточкам':level===2?'Дуэль · угадай снимок':'Один игрок · угадай снимок';if(level===1){show('level1');hide('level2');renderL1();if(st.answerShown){show('answer');hide('l1actions');show('judge')}}else{hide('level1');show('level2');if(roundData.length)renderRound(true);else renderRound()}if(level===2&&roundData.length){st.inputs?.forEach(x=>{const el=$('chains').querySelector(`input[data-player="${x.p}"][data-card="${x.i}"]`);if(el){el.value=x.value||'';el.disabled=!!x.disabled}});if(roundChecked){roundData.forEach((g,p)=>g.cards.forEach((c,i)=>{const inp=$('chains').querySelector(`input[data-player="${p}"][data-card="${i}"]`);if(inp)inp.disabled=true;$(`verdict-${p}-${i}`).innerHTML=`<span class="${c.grade===1?'ok':'no'}">Сохранено: ${c.grade===1?'верно':'неверно'} · ${esc(duelAnswerFor(c))}</span>`;show(`judge-${p}-${i}`);renderGradeButtons(p,i)}));hide('checkRound');if(roundDone){hide('finalizeRound');show('nextRoundBox')}else{show('finalizeRound')}show('roundResult');if(roundDone){$('score2').innerHTML=scoreHTML();const t=[0,0];roundData.forEach((g,p)=>g.cards.forEach(c=>{if(c.grade===1)t[p]++}));$('roundResult').innerHTML=players.map((n,i)=>`<div class="resultrow"><span>${esc(n)}</span><strong>${t[i]} из 5 очков в раунде</strong></div>`).join('')}else updateRoundTotals()}}scheduleAdaptiveFit();return true}catch(e){console.warn('Не удалось восстановить партию',e);return false}}
function restoreSoloGame(){
 try{
  const raw=localStorage.getItem(SOLO_SAVE_KEY);if(!raw)return false;
  const state=JSON.parse(raw);
  if(![1,2].includes(state.v)||!['photos','questions'].includes(state.kind)||!Array.isArray(state.deck)||!state.deck.length){clearSoloSavedGame();return false}
  const byId=new Map(DATA.map(c=>[String(c.id),c]));
  const restoredDeck=state.deck.map(id=>byId.get(String(id))).filter(Boolean);
  if(restoredDeck.length!==state.deck.length){clearSoloSavedGame();return false}
  const now=Date.now();
  soloKind=state.kind;level=soloKind==='questions'?4:3;
  soloDeck=restoredDeck;soloIndex=Math.max(0,Math.min(Number(state.index)||0,soloDeck.length));
  soloScore=Math.max(0,Number(state.score)||0);soloErrors=Array.isArray(state.errors)?state.errors:[];
  soloDeadline=Number(state.totalDeadline||state.deadline);
  soloQuestionDeadline=Number(state.questionDeadline)||Math.min(now+40000,soloDeadline);
  if(!Number.isFinite(soloDeadline)||!Number.isFinite(soloQuestionDeadline)){clearSoloSavedGame();return false}
  soloTotalSeconds=Math.max(0,Math.ceil((soloDeadline-now)/1000));
  soloSeconds=Math.max(0,Math.ceil((soloQuestionDeadline-now)/1000));
  soloRecord=Number(getSoloRecords()[soloRecordKey(state.name,soloKind)]?.record)||0;
  soloStarted=true;soloFinished=false;soloInputLocked=false;soloCloudReady=false;soloCloudName='';
  if(soloAdvanceTimeout){clearTimeout(soloAdvanceTimeout);soloAdvanceTimeout=null}
  players=[String(state.name||'Игрок')];scores=[soloScore];
  $('p1').value=players[0];$('soloModeTitle').textContent=soloKind==='questions'?'ВОПРОСЫ ПО КАРТОЧКАМ':'УГАДАЙ СНИМОК';
  hide('setup');hide('game');hide('finish');hide('soloReview');show('solo');
  const frame=document.querySelector('.site-frame');frame.classList.add('is-game-active');frame.classList.remove('is-level1','is-level2');
  applySoloPageLayout();setSoloCloudStatus('Восстановлена незавершённая одиночная игра.');
  bindSoloControls();updateSoloTimer();
  if(soloTotalSeconds<=0){finishSolo();return true}
  soloNext(String(state.answer||''),true);startSoloTimer();syncSoloCloud(players[0],soloKind);
  return true;
 }catch(error){console.warn('Не удалось восстановить одиночную игру',error);clearSoloSavedGame();return false}
}
function init(){try{if(!Array.isArray(window.VZGLYAD_CARDS))throw Error('Колода не найдена');DATA=window.VZGLYAD_CARDS;const ids=new Set(DATA.map(c=>c.id));const archived=DATA.filter(c=>c.archive!==false).map(c=>c.id);if(DATA.length!==156||ids.size!==156||archived.length!==155||archived.includes(110)||!ids.has('extra-110')||!Array.from({length:156},(_,i)=>i+1).filter(id=>id!==110).every(id=>archived.includes(id)))throw Error('Нарушена структура колоды: архивный индекс 110 выведен из обращения');$('start').disabled=false}catch(e){$('start').disabled=true;$('start').textContent='Ошибка загрузки колоды';console.error(e)}}
$('level').addEventListener('change',()=>{const mode=+$('level').value;if(mode===2){show('roundSetup');hide('l1DeckSetup');show('p2Field');$('p1Field').firstChild.textContent='Игрок 1'}else{hide('roundSetup');if(mode===1){show('l1DeckSetup');show('p2Field');$('p1Field').firstChild.textContent='Игрок 1'}else{hide('l1DeckSetup');hide('p2Field');$('p1Field').firstChild.textContent='Ваше имя'}}});
async function startGame(){
 const mode=Number($('level').value),name1=$('p1').value.trim()||'Игрок 1',name2=$('p2').value.trim()||'Игрок 2';
 level=[1,2,3,4].includes(mode)?mode:1;players=(level===3||level===4)?[name1]:[name1,name2];scores=players.map(()=>0);
 hide('setup');hide('finish');hide('soloReview');hide('solo');
 const frame=document.querySelector('.site-frame');frame.classList.add('is-game-active');frame.classList.remove('is-level1','is-level2');
 if(level===3||level===4){window.scrollTo(0,0);hide('game');await startSolo(level===4?'questions':'photos');return}
 clearSoloSavedGame();stopSoloTimer();soloStarted=false;soloDeadline=0;soloQuestionDeadline=0;soloSeconds=40;soloTotalSeconds=600;
 show('game');frame.classList.toggle('is-level1',level===1);frame.classList.toggle('is-level2',level===2);
 $('modeLabel').textContent=level===1?'Вопросы по карточкам':'Дуэль · угадай снимок';
 if(level===1)startL1();else{window.scrollTo(0,0);startL2();}
}
$('start').addEventListener('click',startGame);
function returnToSetup(force=false){
 if(!force&&!window.confirm('Вернуться в меню? Текущий игровой прогресс будет сброшен.'))return;
 stopSoloTimer();if(soloAdvanceTimeout){clearTimeout(soloAdvanceTimeout);soloAdvanceTimeout=null}
 soloStarted=false;soloInputLocked=false;soloFinished=false;soloDeadline=0;soloQuestionDeadline=0;soloSeconds=40;soloTotalSeconds=600;clearSoloSavedGame();try{localStorage.removeItem(SAVE_KEY)}catch(e){}
 hide('game');hide('finish');hide('solo');hide('soloReview');show('setup');document.querySelector('.site-frame').classList.remove('is-game-active','is-level1','is-level2')
}
$('menu').onclick=()=>returnToSetup(false);$('soloMenu').onclick=()=>returnToSetup(false);$('again').onclick=()=>returnToSetup(true);
function startL1(){hide('level2');show('level1');const selected=$('deckCount').value;const count=selected==='all'?DATA.length:Number(selected);deck=shuffle(DATA).slice(0,count);idx=0;turn=0;renderL1()}
function renderL1(){
 if(idx>=deck.length){finish();return}
 const c=deck[idx],face=$('face');face.onload=scheduleAdaptiveFit;face.alt='Карточка '+String(c.id??(idx+1));
 face.src=c.face;
 face.dataset.caption='Карточка '+(c.id??(idx+1));face.onclick=()=>window.openGamePhoto(face.src,face.dataset.caption,face);face.style.cursor='zoom-in';
 $('answer').textContent=c.answer;hide('answer');show('l1actions');hide('judge');$('turn').textContent='Ход: '+players[turn];
 $('progress').textContent='Карточка '+(idx+1)+' из '+deck.length;$('score1').innerHTML=scoreHTML();scheduleAdaptiveFit();persistGame()
}
$('show').onclick=()=>{show('answer');hide('l1actions');show('judge');scheduleAdaptiveFit();persistGame()};
$('l1right').onclick=()=>{scores[turn]++;idx++;turn=(turn+1)%players.length;renderL1();scheduleAdaptiveFit();persistGame()};
$('l1wrong').onclick=()=>{idx++;turn=(turn+1)%players.length;renderL1();scheduleAdaptiveFit();persistGame()};
async function syncSoloCloud(name,kind){
 try{
  const deviceId=getDeviceId();if(!deviceId)throw new Error('Не удалось определить этот браузер');
  const profile=await gameApi('/api/player?deviceId='+encodeURIComponent(deviceId));
  if(profile.player?.name&&(!name||name==='Игрок 1'||name==='Игрок'))name=profile.player.name;
  $('p1').value=name;try{localStorage.setItem(SOLO_LAST_NAME_KEY,name)}catch(e){}
  await registerSoloPlayer(name);
  const remote=await loadRemoteSoloRecord(kind),local=getSoloRecords()[soloRecordKey(name,kind)];
  soloRecord=Math.max(remote,Number(local?.record)||0);
  updateSoloProgress();
  setSoloCloudStatus('Игрок зарегистрирован. Имя закреплено за этим браузером; рекорды синхронизируются онлайн.');
  saveSoloState();
 }catch(error){
  soloCloudReady=false;
  setSoloCloudStatus('Нет связи с сервером достижений. Игра доступна офлайн; результат сохранится в этом браузере.');
 }
}
function applySoloPageLayout(){
 const frame=document.querySelector('.site-frame'),cardBox=$('soloCardbox');
 $('solo').classList.toggle('is-question-mode',soloKind==='questions');
 $('solo').classList.toggle('is-photo-mode',soloKind==='photos');
 // Both solo modes share the same card container and the main level-1 layout.
 if(cardBox){cardBox.classList.add('cardbox');cardBox.classList.remove('solo-photo')}
 frame.classList.add('is-level1');
 frame.classList.remove('is-level2');
}
function bindSoloControls(){
 $('soloSubmit').onclick=()=>submitSolo(false);
 $('soloSkip').onclick=()=>submitSolo(true);
 $('soloAnswer').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();submitSolo(false)}};
 $('soloAnswer').oninput=saveSoloState;
}
function startSolo(kind='photos'){
 soloKind=kind;
 applySoloPageLayout();
 $('soloModeTitle').textContent=kind==='questions'?'ВОПРОСЫ ПО КАРТОЧКАМ':'УГАДАЙ СНИМОК';
 hide('game');hide('level1');hide('level2');show('solo');hide('finish');hide('soloReview');
 try{localStorage.removeItem(SAVE_KEY)}catch(e){}
 soloDeck=shuffle(DATA.filter(c=>c.archive!==false));
 soloIndex=0;soloScore=0;soloErrors=[];const now=Date.now();soloDeadline=now+10*60*1000;soloQuestionDeadline=now+40*1000;soloSeconds=40;soloTotalSeconds=600;
 soloStarted=true;soloFinished=false;soloInputLocked=false;soloCloudReady=false;soloCloudName='';
 if(soloAdvanceTimeout){clearTimeout(soloAdvanceTimeout);soloAdvanceTimeout=null}
 const name=$('p1').value.trim()||'Игрок';$('p1').value=name;
 const local=getSoloRecords()[soloRecordKey(name,soloKind)];soloRecord=Number(local?.record)||0;
 setSoloCloudStatus('Проверяем профиль и общий рекорд…');
 bindSoloControls();updateSoloTimer();soloNext();startSoloTimer();
 window.scrollTo(0,0);
 syncSoloCloud(name,kind);
}
function startL2(){hide('level1');show('level2');totalRounds=+$('rounds').value;deck=shuffle(DATA);round=0;usedCardIds=new Set();renderRound()}
function renderRound(restoring=false){if(round>=totalRounds||(!roundData.length&&deck.length<10)){finish();return}if(!restoring||!roundData.length){roundData=[];for(let p=0;p<2;p++){const cards=deck.splice(0,5);for(const card of cards){if(usedCardIds.has(card.id))throw Error('Карточка уже использовалась: '+card.id);usedCardIds.add(card.id)}roundData.push({cards})}roundChecked=false;roundDone=false;}$('roundLabel').textContent=`Раунд ${round+1} из ${totalRounds}`;$('roundProgress').textContent=`Осталось в колоде: ${deck.length}`;$('score2').innerHTML=scoreHTML();renderDuelGrid();$('roundStatus').textContent='Каждая карточка разыгрывается только один раз и закреплена за своим игроком. При неверном ответе соперник её не получает. Заполните десять полей, затем проверьте ответы; после проверки оценку можно скорректировать вручную.';show('checkRound');hide('finalizeRound');hide('roundResult');hide('nextRoundBox');scheduleAdaptiveFit();persistGame()}
function renderDuelGrid(){
 let html='<div class="round-board"><div class="duel-grid player-duel-grid">';
 for(let p=0;p<2;p++){
  const firstHeading=p===1?'КАРТОЧКИ':'ОТВЕТЫ',secondHeading=p===1?'ОТВЕТЫ':'КАРТОЧКИ';
  html+='<section class="player-duel" data-player="'+p+'"><div class="duel-heading">'+firstHeading+' · '+esc(players[p]).toUpperCase()+'</div><div class="duel-heading">'+secondHeading+' · '+esc(players[p]).toUpperCase()+'</div>';
  for(let row=0;row<5;row++){
   const card=roundData[p].cards[row];
   const answerCell='<div class="answer-cell"><div class="answer-label">'+esc(players[p])+' · ответ '+(row+1)+'</div><input class="answer-input" type="text" autocomplete="off" data-player="'+p+'" data-card="'+row+'" aria-label="Ответ '+esc(players[p])+', карточка '+(row+1)+'" placeholder="Ответ '+(row+1)+'"><div class="auto-verdict" id="verdict-'+p+'-'+row+'"></div><div class="judge-controls hidden" id="judge-'+p+'-'+row+'"><button class="judge-button" data-grade="1" data-player="'+p+'" data-card="'+row+'">Верно</button><button class="judge-button" data-grade="0" data-player="'+p+'" data-card="'+row+'">Неверно</button></div></div>';
   const photoCell='<div class="photo-cell"><img src="'+esc(card.photo)+'" alt="Карточка '+(row+1)+' для '+esc(players[p])+'" loading="eager" data-lightbox="'+esc(card.photo)+'" data-caption="'+esc(players[p])+' · карточка '+(row+1)+'"></div>';
   html+='<div class="duel-pair" data-player="'+p+'" data-card="'+row+'">'+(p===1?photoCell+answerCell:answerCell+photoCell)+'</div>';
  }
  html+='</section>';
 }
 html+='</div></div>';$('chains').innerHTML=html;syncDuelTabs();
 $('chains').querySelectorAll('[data-lightbox]').forEach(img=>img.addEventListener('click',()=>window.openGamePhoto(img.currentSrc||img.src,img.dataset.caption,img)));scheduleAdaptiveFit();
}
function syncDuelTabs(){
 const tabs=$('duelTabs'),grid=$('chains').querySelector('.duel-grid');
 if(!grid){hide('duelTabs');return}
 if(!window.matchMedia('(max-width: 650px)').matches){hide('duelTabs');delete grid.dataset.activePlayer;return}
 show('duelTabs');const active=grid.dataset.activePlayer==='1'?'1':'0';grid.dataset.activePlayer=active;
 tabs.querySelectorAll('[data-player-tab]').forEach(button=>{
  const selected=button.dataset.playerTab===active;button.classList.toggle('button-primary',selected);button.classList.toggle('button-quiet',!selected);button.setAttribute('aria-selected',String(selected));
  button.onclick=()=>{grid.dataset.activePlayer=button.dataset.playerTab;syncDuelTabs();scheduleAdaptiveFit()};
 });
}
function setManualGrade(p,i,value){const item=roundData[p].cards[i];item.grade=value;item.manual=true;renderGradeButtons(p,i);updateRoundTotals()}
function renderGradeButtons(p,i){const item=roundData[p].cards[i],wrap=$(`judge-${p}-${i}`);wrap.querySelectorAll('button').forEach(btn=>{const selected=Number(btn.dataset.grade)===item.grade;btn.classList.toggle('selected-correct',selected&&item.grade===1);btn.classList.toggle('selected-wrong',selected&&item.grade===0);btn.disabled=roundDone})}
function updateRoundTotals(){const totals=[0,0];roundData.forEach((chain,p)=>chain.cards.forEach(c=>{if(c.grade===1)totals[p]++}));$('score2').innerHTML=players.map((p,i)=>`<div class="score"><b>${esc(p)}</b>: ${scores[i]+totals[i]} очк. <small>(${scores[i]} + ${totals[i]} в раунде)</small></div>`).join('');$('roundResult').innerHTML=players.map((p,i)=>`<div class="resultrow"><span>${esc(p)}</span><strong>${totals[i]} из 5 очков</strong></div>`).join('');return totals}
$('chains').addEventListener('click',e=>{const btn=e.target.closest('button[data-grade]');if(!btn||roundDone||!roundChecked)return;setManualGrade(+btn.dataset.player,+btn.dataset.card,+btn.dataset.grade);persistGame()});$('chains').addEventListener('input',e=>{if(e.target.matches('.answer-input'))persistGame()});
$('checkRound').onclick=()=>{if(roundChecked||roundDone)return;roundData.forEach((chain,p)=>chain.cards.forEach((c,i)=>{const input=$(`chains`).querySelector(`input[data-player="${p}"][data-card="${i}"]`);const accepted=duelAnswerFor(c);const ok=answerMatches(input.value,accepted);c.grade=ok?1:0;c.manual=false;input.disabled=true;$(`verdict-${p}-${i}`).innerHTML=`<span class="${ok?'ok':'no'}">Автоматически: ${ok?'верно':'неверно'} · ${esc(accepted)}</span>`;show(`judge-${p}-${i}`);renderGradeButtons(p,i)}));roundChecked=true;hide('checkRound');show('finalizeRound');$('roundStatus').textContent='Автоматическая проверка выполнена. При необходимости нажмите «Верно» или «Неверно» у каждой карточки. Итог пока предварительный.';show('roundResult');updateRoundTotals();scheduleAdaptiveFit();persistGame()};
$('finalizeRound').onclick=()=>{if(!roundChecked||roundDone)return;const totals=updateRoundTotals();scores[0]+=totals[0];scores[1]+=totals[1];roundDone=true;roundData.forEach((chain,p)=>chain.cards.forEach((c,i)=>{renderGradeButtons(p,i);$(`verdict-${p}-${i}`).innerHTML+=c.manual?' <span>· оценка изменена вручную</span>':''}));$('score2').innerHTML=scoreHTML();$('roundStatus').textContent='Раунд завершён. Все десять карточек использованы и больше не возвращаются в колоду. Оценки зафиксированы.';hide('finalizeRound');show('nextRoundBox');$('roundResult').innerHTML=players.map((p,i)=>`<div class="resultrow"><span>${esc(p)}</span><strong>${totals[i]} из 5 очков в раунде</strong></div>`).join('');scheduleAdaptiveFit();persistGame()};
$('nextRound').onclick=()=>{round++;roundData=[];renderRound();persistGame()};
function finish(){persistGame();hide('game');document.querySelector('.site-frame').classList.remove('is-game-active','is-level1','is-level2');show('finish');const max=Math.max(...scores),winners=players.filter((p,i)=>scores[i]===max);$('finalText').innerHTML=`<div class="scores">${scoreHTML()}</div><h3>${winners.length===1?'Победитель: '+esc(winners[0]):'Ничья: '+winners.map(esc).join(' и ')}</h3>`}
window.addEventListener('resize',()=>{syncDuelTabs();scheduleAdaptiveFit()},{passive:true});window.addEventListener('orientationchange',()=>{syncDuelTabs();scheduleAdaptiveFit()},{passive:true});if(window.visualViewport){window.visualViewport.addEventListener('resize',scheduleAdaptiveFit,{passive:true});window.visualViewport.addEventListener('scroll',scheduleAdaptiveFit,{passive:true})}
try{const savedName=localStorage.getItem(SOLO_LAST_NAME_KEY);if(savedName)$('p1').value=savedName}catch(e){}
init();if(DATA.length===156){if(!restoreSoloGame())restoreGame()}
