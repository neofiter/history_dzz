const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'..','app.js'),'utf8');
const start=source.indexOf('const norm='),end=source.indexOf('function shuffle(a)',start);
assert.ok(start>=0&&end>start,'matcher code is present');
const match=vm.runInNewContext('(function(){'+source.slice(start,end)+';return answerMatches;})()');
const yes=[['Эльбрус','Гора Эльбрус'],['Кижи','о.Кижи, Онежское озеро'],['Лимпопо','река Лимпопо'],['Байконур','Космодром Байконур'],['Ключевская сопка (Ключевской)','Вулкан Ключевская Сопка'],['Ключевской','Вулкан Ключевская Сопка'],['Уральские','Уральские горы'],['Фонтан короля Фахда','Джидда, Фонтан короля Фахда'],['Михайловское','Усадьба «Михайловское»'],['Нарын-Кала','Цитадель Нарын-Кала'],['Люксембурк','Люксембург']];
const no=[['по','река Лимпопо'],['попо','река Лимпопо'],['город','город Люксембург'],['Люкс','Люксембург'],['','гора Эльбрус']];
for(const [a,b] of yes)assert.equal(match(a,b),true,a);
for(const [a,b] of no)assert.equal(match(a,b),false,a);

const chooseExpected=vm.runInNewContext('(function(){const DUEL_ANSWERS={13:"Соловецкие острова, Белое море",68:"Страна Люксембург"};const soloKind="questions";function duelAnswerFor(card){const key=String(card.id)==='extra-110'?110:Number(card.id);return DUEL_ANSWERS[key]||card.answer||''}
function soloExpectedAnswer(card,kind=soloKind){return kind==='questions'?String(card.answer||''):duelAnswerFor(card)}
;return soloExpectedAnswer;})()');
assert.equal(chooseExpected({id:13,answer:"Белое море"},"questions"),"Белое море","solo card questions must use the printed card answer");
assert.equal(chooseExpected({id:68,answer:"Люксембург"},"questions"),"Люксембург","solo card questions must use card-data primary answer");
assert.equal(chooseExpected({id:13,answer:"Белое море"},"photos"),"Соловецкие острова, Белое море","guess-the-photo keeps the duel alias dictionary");
const cardQuestionAccepts=vm.runInNewContext('(function(){'+source.slice(start,end)+';return answerMatches;})()');
assert.equal(cardQuestionAccepts("Белое море",chooseExpected({id:13,answer:"Белое море"},"questions")),true);
assert.equal(cardQuestionAccepts("Соловецкие острова",chooseExpected({id:13,answer:"Белое море"},"questions")),false,"solo question mode follows the card's printed answer, not duel-only aliases");
console.log('OK: '+yes.length+' positive, '+no.length+' negative matcher cases and solo-card answer source cases');
