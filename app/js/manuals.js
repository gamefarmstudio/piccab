// Piccab — 📜 ตำราวิชา: every picture-library category is a manual and its scenes are the chapters. Practise a manual
// through and earn a title (ฉายา) in three steps — 📖 ศิษย์ (every word passed), ⚔️ จอมยุทธ์ (★ on every word),
// 🏯 ปรมาจารย์ (every word kept through its 7-day review). Not part of the path by school year.
// Worked out from progress already on this device; earned titles are remembered (pv-titles, the earlier day) and the one
// chosen to show (pv-title, "category:step") follows the account (🎮 game sync) and is shown to friends and the class.
import { $, el, ic, progress, S, scenes, store, tally, toast, UI } from './core.js';
import { dayNo, srsOf } from './progress.js';
import { goHome, openScene } from './scene.js';
import { renderGallery } from './home.js';
import { user } from './account.js';
import { classApi } from './classes.js';
import { reportFriendStatsSoon } from './friends.js';
import { addGalleryScene, catName, GAL, galMine, loadGallery } from './gallery.js';
import { stageLabel } from './path.js';
import { ACH, showAchPop } from './journey.js';

var MAN={ open:null, sent:null, t:null };
var TIERS=[
  { t:1, e:'📖', th:'ศิษย์', en:'Disciple', how:'ผ่านทุกคำในตำรา', k:'passed', mode:'learn' },
  { t:2, e:'⚔️', th:'จอมยุทธ์', en:'Warrior', how:'ได้ ★ ทุกคำ (พิมพ์ถูกเองโดยไม่ใช้ตัวช่วย)', k:'stars', mode:'quiz' },
  { t:3, e:'🏯', th:'ปรมาจารย์', en:'Grandmaster', how:'ทบทวนจนจำได้นาน: ตอบถูกในรอบทบทวน 7 วันครบทุกคำ', k:'kept', mode:'quiz' }];
const TITLE_RE=/^[a-z][a-z0-9-]{1,30}:[1-3]$/;
const KEPT_STEP=4;   // the spaced-repetition step after the 7-day review was answered right (1 → 3 → 7 → 14 days)

// the manuals: categories of the picture library that have published scenes (null: not loaded yet)
function manuals(){
  if(!GAL.data) return null;
  const list=GAL.data.scenes||[];
  return (GAL.data.categories||[]).map(c=>({ cat:c, chapters:list.filter(g=>g.category===c.id) })).filter(m=>m.chapters.length);
}
// one chapter: the learner's copy of the scene (if added) and how far each word has come (progress is per item id, English)
function chapterProg(g){
  const sid=galMine(g.id), sc=sid && scenes().find(x=>x.id===sid);
  if(!sc) return { sid:null, n:g.word_count||0, passed:0, stars:0, kept:0 };
  const p=progress[sid]||{}, its=sc.items||{}, ids=Object.keys(its).filter(i=>its[i] && its[i].word);
  let passed=0, stars=0, kept=0;
  for(const i of ids){
    if(p.done && p.done[i]){ passed++; const r=srsOf(sid,i); if(r && !r.legacy && r.b>=KEPT_STEP) kept++; }
    if(p.star && p.star[i]) stars++;
  }
  return { sid, n:ids.length, passed, stars, kept };
}
// a manual: totals and the step reached (each step needs the one before)
function manualProg(m){
  const ch=m.chapters.map(g=>({ g, ...chapterProg(g) })), s={ n:0, passed:0, stars:0, kept:0 };
  ch.forEach(c=>{ for(const k in s) s[k]+=c[k]; });
  let tier=0;
  if(s.n && ch.every(c=>c.sid)) for(const T of TIERS){ if(s[T.k]>=s.n) tier=T.t; else break; }
  return { ...s, tier, ch };
}
const plainName=c=>UI==='en' ? c.name_en : String(c.name_th||'').replace(/\s*\([^)]*\)\s*$/,'');
function titleName(code){
  if(!TITLE_RE.test(String(code||'')) || !GAL.data) return '';
  const [cid,t]=code.split(':'), c=(GAL.data.categories||[]).find(x=>x.id===cid), T=TIERS[+t-1];
  if(!c || !T) return '';
  return UI==='en' ? `${T.e} ${T.en} of ${c.name_en}` : `${T.e} ${T.th}แห่ง${plainName(c)}`;
}
function titlesEarned(){ const v=store.get('pv-titles',null); return v && typeof v==='object' ? v : {}; }
function titleShown(){ const v=store.get('pv-title',''); return TITLE_RE.test(v) && titlesEarned()[v.split(':')[0]] ? v : ''; }
// the title shown next to a name (friends, class): '' when unknown, the gallery not loaded, or not valid
function titleOf(code){ return code && TITLE_RE.test(code) ? titleName(code) : ''; }
function titleTag(code){
  if(code && TITLE_RE.test(code) && !GAL.data && !GAL.busy && navigator.onLine!==false) loadGallery();   // names come from the library's categories; it redraws when loaded
  const t=titleOf(code); return t ? el('span',{class:'ttag','data-noi18n':'',text:t}) : null;
}

// After practising: a new step reached → remember it (the first time on this device quietly), celebrate, show it
function titleCheckSoon(){ clearTimeout(MAN.t); MAN.t=setTimeout(titleCheck, 1500); }
function titleCheck(){
  const ms=manuals();
  if(!ms){ if(!GAL.busy && navigator.onLine!==false) loadGallery().then(()=>{ if(GAL.data) titleCheck(); }); return; }
  const old=store.get('pv-titles',null), earned={ ...(old||{}) }, today=dayNo(), fresh=[];
  for(const m of ms){
    const P=manualProg(m), cid=m.cat.id, had=earned[cid] ? earned[cid].t|0 : 0;
    if(P.tier>had){ earned[cid]={ t:P.tier, d:today }; fresh.push(cid+':'+P.tier); }
  }
  if(!fresh.length && old) return;
  store.set('pv-titles', earned);
  if(fresh.length && !titleShown()) store.set('pv-title', fresh[fresh.length-1]);
  if(old) fresh.forEach(code=>ACH.queue.push({ kind:'note', e:'🎖️', s:'ได้ฉายาใหม่!', b:titleName(code) }));
  if(old && fresh.length){ tally('title'); showAchPop(); }
  if(fresh.length && (S.view==='home' || S.view==='journey')) renderGallery();   // the tile / page shows the new title
  titleSendSoon();
}
// the chosen title, to the account's friends profile and classes (only when it changed)
function titleSendSoon(){ clearTimeout(MAN.st); MAN.st=setTimeout(titleSend, 5000); }
async function titleSend(){
  if(!user || navigator.onLine===false) return;
  const t=titleShown(), sent=store.get('pv-title-sent',null);
  if(sent===t) return;
  const r=await classApi('POST','/title',{ title:t||null }).catch(()=>({ok:false}));
  if(r.ok) store.set('pv-title-sent', t);
  reportFriendStatsSoon();
}
function setShownTitle(code){ store.set('pv-title', code||''); titleSendSoon(); renderManuals(); }

// ---------- the page ----------
// practise a chapter: add the scene to the learner's library first if needed
async function practise(g, mode){
  let sid=galMine(g.id);
  if(!sid){
    try{ sid=await addGalleryScene(g, null); toast('เก็บบทนี้เข้าคลังแล้ว ✓'); }
    catch(e){ toast('เก็บไม่สำเร็จ ตรวจอินเทอร์เน็ตแล้วลองใหม่'); return; }
  }
  openScene(sid, mode||'learn');
}
const bar=(have,n)=>el('span',{class:'pbar'}, el('i',{style:`width:${n ? Math.round(have/n*100) : 0}%`}));
// What a manual holds, to decide before training (from the library list: levels, words, sentences)
const PER_DAY=10;   // words a day, for "about how long"
function manualInfo(m){
  const levels=[...new Set(m.chapters.map(g=>stageLabel(g)).filter(Boolean))];
  // chapter names: without the part they all share ("Phrasal verbs: give" → "give")
  const pre=(()=>{ const t=m.chapters.map(g=>String(g.title||'')); const i=t[0] ? t[0].indexOf(': ') : -1;
    return i>0 && t.every(x=>x.startsWith(t[0].slice(0,i+2))) ? i+2 : 0; })();
  const names=m.chapters.map(g=>String(g.title||'').slice(pre));
  // two words from each chapter, up to eight
  const sample=[]; for(const g of m.chapters){ for(const [w] of (g.wl||[]).slice(0,2)) if(sample.length<8) sample.push(w); }
  const n=m.chapters.reduce((a,g)=>a+(g.word_count||0),0), sent=m.chapters.reduce((a,g)=>a+(g.sentence_count||0),0);
  return { levels, names, sample, n, sent, days:Math.max(1, Math.ceil(n/PER_DAY)) };
}
function aboutBox(m){
  const I=manualInfo(m);
  return el('div',{class:'mabout'},
    el('b',{text:'เกี่ยวกับตำรานี้'}),
    I.levels.length ? el('p',{}, el('span',{class:'mk',text:'ระดับ'}), el('span',{'data-noi18n':'',text:I.levels.join(' / ')})) : null,
    el('p',{}, el('span',{class:'mk',text:`${m.chapters.length} บท`}), el('span',{class:'mchips'}, ...I.names.map(x=>el('span',{class:'pill','data-noi18n':'',text:x})))),
    I.sample.length ? el('p',{}, el('span',{class:'mk',text:'ตัวอย่างคำ'}), el('span',{'data-noi18n':'',text:I.sample.join(', ')+(I.n>I.sample.length?' …':'')})) : null,
    el('p',{class:'mmeta'}, el('span',{text:`📝 ${I.n} คำ`}), I.sent ? el('span',{text:`💬 ${I.sent} ประโยคตัวอย่าง`}) : null,
      el('span',{text:`⏱ ฝึกวันละ ${PER_DAY} คำ ประมาณ ${I.days} วันได้ขั้นแรก`})));
}
function manualTile(){
  const t=titleShown();
  return el('button',{type:'button',class:'tile mtile',onclick:()=>goHome('manuals')},
    el('span',{class:'ic mic','aria-hidden':'true',text:'📜'}),
    el('span',{class:'grow'}, el('b',{text:'ตำราวิชา'}),
      t && GAL.data ? el('small',{'data-noi18n':'',text:titleName(t)}) : el('small',{text:'ฝึกให้จบเล่ม ได้ฉายา'})),
    ic('chevron_right'));
}
function renderManuals(){
  const v=$('#manualsView'); if(!v) return; v.innerHTML='';
  v.append(el('div',{class:'ghead'}, el('h2',{text:'📜 ตำราวิชา'}), el('p',{text:'เลือกตำราที่อยากฝึก ฝึกครบแต่ละขั้นได้ฉายา · ไม่ขึ้นกับระดับชั้น'})));
  const ms=manuals();
  if(!ms){
    v.append(el('p',{class:'note',text: GAL.data===null && navigator.onLine===false ? 'ต่ออินเทอร์เน็ตเพื่อโหลดตำรา' : 'กำลังโหลดตำรา…'}));
    loadGallery().then(()=>{ if(S.view==='manuals') renderManuals(); });
    return;
  }
  titleCheck();
  // my titles
  const earned=titlesEarned(), shown=titleShown(), codes=[];
  for(const [cid,x] of Object.entries(earned)) for(let t=1; t<=(x.t|0); t++) codes.push(cid+':'+t);
  const mine=codes.filter(c=>titleName(c));
  if(mine.length){
    v.append(el('h3',{class:'psub',text:'🎖️ ฉายาของฉัน'}),
      el('div',{class:'mtitles',role:'group','aria-label':'ฉายาที่จะแสดง'}, ...mine.map(c=>el('button',{type:'button',class:'mtitle'+(c===shown?' on':''),'aria-pressed':String(c===shown),
        title: c===shown ? 'แสดงอยู่' : 'แตะเพื่อแสดงฉายานี้', onclick:()=>setShownTitle(c===shown ? '' : c)}, el('span',{'data-noi18n':'',text:titleName(c)}), c===shown ? el('small',{text:'✓ แสดงอยู่'}) : null))),
      el('p',{class:'note small',text:'ฉายาที่เลือกจะแสดงให้เพื่อนและห้องเรียนเห็น · แตะอีกครั้งเพื่อไม่แสดง'}));
  }
  const m=MAN.open && ms.find(x=>x.cat.id===MAN.open);
  if(m) return manualDetail(v, m);
  MAN.open=null;
  v.append(el('h3',{class:'psub',text:'เลือกตำรา'}),
    el('div',{class:'mgrid'}, ...ms.map(x=>{
      const P=manualProg(x), T=P.tier ? TIERS[P.tier-1] : null;
      return el('button',{type:'button',class:'mcard'+(P.tier===3?' done':''),onclick:()=>{ MAN.open=x.cat.id; renderManuals(); window.scrollTo(0,0); }},
        el('span',{class:'mce','aria-hidden':'true',text:x.cat.emoji||'📘'}),
        el('b',{'data-noi18n':'',text:catName(x.cat)}),
        el('small',{text:`${x.chapters.length} บท · ${P.n} คำ`}),
        (()=>{ const I=manualInfo(x); return el('span',{class:'msample','data-noi18n':'',text:[I.levels[0], I.sample.slice(0,3).join(', ')].filter(Boolean).join(' · ')}); })(),
        el('span',{class:'mstep'+(T?' got':'')}, T ? el('span',{'data-noi18n':'',text:titleName(x.cat.id+':'+P.tier)}) : el('span',{text:P.passed ? `ฝึกแล้ว ${P.passed}/${P.n} คำ` : 'ยังไม่เริ่ม'})),
        el('span',{class:'msteps','aria-hidden':'true'}, ...TIERS.map(t=>el('i',{class:P.tier>=t.t?'on':''}))));
    })));
}
function manualDetail(v, m){
  const P=manualProg(m), goal=TIERS[P.tier] || null;      // the next step (null: all three done)
  const next=goal ? P.ch.find(c=>!c.sid || c[goal.k]<c.n) : null;
  v.append(el('button',{type:'button',class:'linkbtn mback',onclick:()=>{ MAN.open=null; renderManuals(); }}, '← ', el('span',{text:'ตำราทั้งหมด'})),
    el('div',{class:'mhead'}, el('span',{class:'mce','aria-hidden':'true',text:m.cat.emoji||'📘'}),
      el('div',{class:'grow'}, el('h3',{'data-noi18n':'',text:catName(m.cat)}), el('small',{text:`${m.chapters.length} บท · ${P.n} คำ`}))));
  const started=P.ch.some(c=>c.sid);
  v.append(started ? el('details',{class:'mabwrap'}, el('summary',{text:'ℹ️ เกี่ยวกับตำรานี้'}), aboutBox(m)) : aboutBox(m));
  // the three steps
  v.append(el('div',{class:'mladder'}, ...TIERS.map(T=>{
    const have=Math.min(P[T.k], P.n), got=P.tier>=T.t, now=goal && goal.t===T.t;
    return el('div',{class:'mrung'+(got?' got':now?' now':' lock')},
      el('span',{class:'mre','aria-hidden':'true',text: got || now ? T.e : '🔒'}),
      el('div',{class:'grow'}, el('b',{'data-noi18n':'',text:titleName(m.cat.id+':'+T.t)}), el('small',{text:T.how}),
        !got ? el('span',{class:'mprog'}, bar(have,P.n), el('small',{text:`${have}/${P.n}`})) : null),
      got ? el('em',{text:'✓ ได้แล้ว'}) : now ? el('em',{class:'now',text:'กำลังฝึก'}) : null);
  })));
  if(next){
    const go=el('button',{class:'primary mgo'}, '▶ ', el('span',{text: next.sid ? 'ฝึกต่อ' : 'เริ่มบท'}), ' ', el('span',{'data-noi18n':'',text:next.g.title}));
    go.addEventListener('click',async()=>{ go.disabled=true; await practise(next.g, goal.mode); go.disabled=false; });
    v.append(el('div',{class:'row mnext'}, go));
    if(goal.t===3) v.append(el('p',{class:'note small',text:'คำที่ผ่านแล้วจะถึงรอบทบทวนหลัง 1, 3 และ 7 วัน · มาฝึกตามรอบ ตอบถูกในรอบ 7 วันครบทุกคำ = ปรมาจารย์'}));
  } else v.append(el('p',{class:'mdone',text:'🏯 สำเร็จวิชาครบทั้ง 3 ขั้นแล้ว!'}));
  // chapters
  v.append(el('h3',{class:'psub',text:'บทในตำรา'}),
    el('div',{class:'mchapters'}, ...P.ch.map((c,i)=>{
      const b=el('button',{class:'mch'+(c.sid?'':' new')}, c.sid ? '▶ ฝึก' : '➕ เริ่ม');
      b.addEventListener('click',async()=>{ b.disabled=true; await practise(c.g, goal && c.sid && c.passed>=c.n ? goal.mode : 'learn'); b.disabled=false; });
      return el('div',{class:'mrow'+(c.sid && c.n && c.kept>=c.n ? ' full' : '')},
        el('span',{class:'mno',text:String(i+1)}),
        el('div',{class:'grow'}, el('b',{'data-noi18n':'',text:c.g.title}),
          el('small',{text: c.sid ? `✓ ${c.passed}/${c.n} · ★ ${c.stars}/${c.n} · 🏯 ${c.kept}/${c.n}` : `${c.n} คำ · ยังไม่เริ่ม`})),
        b);
    })));
}

export { manualTile, renderManuals, titleCheckSoon, titleName, titleSendSoon, titleShown, titleTag };
