// Сохраняет цифры недели из отчёта в kapitany/data/weeks/<дата>.json — архив для сравнения за месяц, квартал, год.
// Запуск: node kapitany/tools/week_snapshot.js <url страницы отчёта> <дата конца недели ГГГГ-ММ-ДД> <неделя «05.12–11.12»>
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const [url,date,label]=process.argv.slice(2);if(!url||!date){console.error('url и дата обязательны');process.exit(1);}
 const b=await chromium.launch();const p=await b.newPage();const E=[];p.on('pageerror',e=>E.push(e.message));
 await p.goto(url,{waitUntil:'domcontentloaded'});await p.waitForTimeout(2000);
 const data=await p.evaluate(()=>{const g=n=>{try{return eval(n)}catch(e){return undefined}};
  const _A=g('ADM')||{},_I=g('IGW')||{},_G=g('GROW')||{},_W=g('WEEK')||{},_V=g('VIDS')||{},_S=g('SIL')||{},_C=g('CASES')||{},_WI=g('WISH')||{},_M=g('MENT')||[];
  const SC={};(window.__SC||[]).forEach(x=>{SC[x.n]={score:x.sc.t,crit:Object.fromEntries(x.sc.C.map(c=>[c.t,c.ok?c.wt:0]))}});
  const names=[...new Set([...Object.keys(_A),...Object.keys(_I)])];
  const P={};for(const n of names){const a=_A[n]||[],i=_I[n]||[],gr=_G[n],w=_W[n],z=_S[n];
   P[n]={role:_M.includes(n)?'наставник':'капитан',
    followers:typeof i[0]==='number'?i[0]:null,growth:gr?gr[1]-gr[0]:null,growthExact:gr?!!gr[2]:null,
    reels:i[1]??null,bestReel:i[2]??null,
    rank:a[0]??null,videos30:a[1]??null,normPct:a[2]??null,members:a[3]??null,
    cases:Math.max((_C[n]||[]).length,a[4]||0),teamVideosWeek:_V[n]??null,
    week:w?{due:w[0],stayed:w[1],left:w[2],deciding:w[3]}:null,
    chat:z?{people:z[0],silent:z[1]}:null,
    wishDreams:_WI[n]?_WI[n].c:null,...(SC[n]||{})};}
  const hdr=(document.body.textContent.match(/Неделя [^\n]{3,40}?20\d\d/)||[''])[0];
  return {header:hdr,people:P};});
 const out={week:label||data.header,endDate:date,savedAt:new Date().toISOString(),source:url,people:data.people};
 const f=path.join(__dirname,'..','data','weeks',date+'.json');fs.writeFileSync(f,JSON.stringify(out,null,1));
 console.log('сохранено',f,Object.keys(data.people).length,'человек; ошибок JS:',E.length);await b.close();})();
