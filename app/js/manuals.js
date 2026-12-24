// Piccab — 📜 ตำราวิชา: every picture-library category is a manual and its scenes are the chapters. Practise a manual
// through and earn a title (ฉายา) in three steps — 📖 ศิษย์ (every word passed), ⚔️ จอมยุทธ์ (★ on every word),
// 🏯 ปรมาจารย์ (every word kept through its 7-day review). Not part of the path by school year.
// Worked out from progress already on this device; earned titles are remembered (pv-titles, the earlier day) and the one
// chosen to show (pv-title, "category:step") follows the account (🎮 game sync) and is shown to friends and the class.
import { $, el, ic, S, scenes, store, tally, toast, UI } from './core.js';
import { dayNo, srsOf } from './progress.js';
import { goHome, openScene } from './scene.js';
import { recent, renderGallery } from './home.js';
import { startDueReview } from './decks.js';
import { user } from './account.js';
import { classApi } from './classes.js';
import { reportFriendStatsSoon } from './friends.js';
import { addGalleryScene, catName, GAL, galMine, loadGallery } from './gallery.js';
import { stageLabel } from './path.js';
import { ACH, showAchPop } from './journey.js';
import { levelBadge, levelDots, setLevel, SURE } from './level.js';
import { focusIds, toggleFocus } from './focus.js';

var MAN={ lv:null, open:null, sent:null, t:null };
var TIERS=[
  { t:1, e:'📖', th:'ศิษย์', en:'Disciple', how:'ผ่านทุกคำในตำรา', k:'passed', mode:'quiz' },
  { t:2, e:'⚔️', th:'จอมยุทธ์', en:'Warrior', how:'ได้ ★ ทุกคำ (พิมพ์ถูกเองโดยไม่ใช้ตัวช่วย)', k:'stars', mode:'quiz' },
  { t:3, e:'🏯', th:'ปรมาจารย์', en:'Grandmaster', how:'ทบทวนจนจำได้นาน: ตอบถูกในรอบทบทวน 7 วันครบทุกคำ', k:'kept', mode:'quiz' }];
const TITLE_RE=/^[a-z][a-z0-9-]{1,30}:[1-3]$/;

// the manuals: categories of the picture library that have published scenes (null: not loaded yet)
function manuals(){
  if(!GAL.data) return null;
  const list=GAL.data.scenes||[];
  return (GAL.data.categories||[]).map(c=>({ cat:c, chapters:list.filter(g=>g.category===c.id) })).filter(m=>m.chapters.length);
}
// one chapter: the learner's copy of the scene (if added) and how far each word has come (progress is per item id, English)
function chapterProg(g){
  const sid=galMine(g.id), sc=sid && scenes().find(x=>x.id===sid);
  return sc ? { sid, ...setLevel(sc,'en') } : { sid:null, n:g.word_count||0, passed:0, stars:0, kept:0, due:0, lv:0, pct:0 };
}
// a manual: totals and the step reached (each step needs the one before)
function manualProg(m){
  const ch=m.chapters.map(g=>({ g, ...chapterProg(g) })), s={ n:0, passed:0, stars:0, kept:0 };
  ch.forEach(c=>{ for(const k in s) s[k]+=c[k]; });
  let tier=0;
  if(s.n && ch.every(c=>c.sid)) for(const T of TIERS){ if(s[T.k]>=s.n) tier=T.t; else break; }
  return { ...s, tier, ch };
}
// where to go on: the chapter practised last that isn't through this step yet, then any started one, then the first new one
function nextChapter(P, goal){
  if(!goal) return null;
  const left=P.ch.filter(c=>!c.sid || c[goal.k]<c.n), mine=left.filter(c=>c.sid);
  return mine.sort((a,b)=>(recent[b.sid]||0)-(recent[a.sid]||0))[0] || left[0] || null;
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
  toast(mode==='quiz' ? 'พิมพ์ให้ถูก ได้ ✓ · ไม่ใช้ตัวช่วย ได้ ★' : 'ดูคำศัพท์ก่อน แล้วไปแท็บ ⌨️ ทบทวน เพื่อเก็บ ✓', 4000);
}
// 🧭 How to earn each step, with a button straight to the practice that counts for it
function dueIn(P){   // words of this manual due for review today, and the day of the next one after that
  const t=dayNo(); let due=0, next=null;
  for(const c of P.ch){ if(!c.sid) continue; const sc=scenes().find(x=>x.id===c.sid); if(!sc) continue;
    for(const i of Object.keys(sc.items||{})){ const r=srsOf(c.sid,i); if(!r) continue; if(r.d<=t) due++; else if(next==null || r.d<next) next=r.d; } }
  return { due, next:next==null ? null : next-t };
}
function guideBox(m, P, goal){
  const first=!store.get('pv-man-guide',false); if(first) store.set('pv-man-guide',true);
  const chap=k=>P.ch.find(c=>!c.sid || c[k]<c.n);
  const go=(label, c, mode)=>{ const b=el('button',{class:'mgbtn'}, label); b.addEventListener('click',async()=>{ b.disabled=true; await practise(c.g, mode); b.disabled=false; }); return b; };
  const D=dueIn(P);
  const steps=[
    { T:TIERS[0], lines:['เปิดบท กดแท็บ ⌨️ ทบทวน แล้วแตะกรอบคำบนภาพ พิมพ์คำศัพท์ให้ถูก (หรือแท็บ 🎤 ฝึกพูด)', 'ยังไม่รู้จักคำ? ดูก่อนได้ที่แท็บ 👁 ดูคำศัพท์ (แท็บนี้ยังไม่นับ ✓)'],
      btn:()=>{ const c=chap('passed'); return c ? go(c.sid ? '⌨️ ไปทบทวนบทที่ค้าง' : '➕ เริ่มบทแรกที่ยังไม่เริ่ม', c, c.sid ? 'quiz' : 'learn') : null; } },
    { T:TIERS[1], lines:['แท็บ ⌨️ ทบทวน: พิมพ์ถูกเอง ไม่กด 💡 คำใบ้ 🔊 ฟัง หรือดูเฉลย และไม่ตอบผิดก่อน', 'คำที่ได้ ✓ แต่ยังไม่มี ★: แตะคำนั้นแล้วพิมพ์ใหม่ · ถ้าเพิ่งใช้ตัวช่วยกับคำนั้น ให้ออกแล้วเข้าบทอีกครั้งก่อน'],
      btn:()=>{ const c=chap('stars'); return c && c.sid ? go('⌨️ ไปเก็บดาว', c, 'quiz') : null; } },
    { T:TIERS[2], lines:['คำที่ผ่านแล้วจะนัดทบทวนหลัง 1 → 3 → 7 วัน ตอบถูกในรอบ 7 วัน = 🏯', 'ทบทวนตามวันนัดที่ปุ่ม 🔁 คำที่ต้องทบทวนวันนี้ (หน้าแรก) · ตอบก่อนวันนัดไม่นับ · ตอบผิดถอย 1 ขั้น'],
      btn:()=>D.due ? (()=>{ const b=el('button',{class:'mgbtn'}, `🔁 ทบทวนคำที่ถึงรอบ (${D.due} คำ)`); b.addEventListener('click',()=>startDueReview('cat:'+m.cat.id)); return b; })()
        : D.next!=null ? el('span',{class:'mgwhen',text: D.next===1 ? 'รอบทบทวนถัดไป: พรุ่งนี้' : `รอบทบทวนถัดไป: อีก ${D.next} วัน`}) : null }];
  const body=el('div',{class:'mguide'},
    el('p',{class:'note small',text:'เก็บทีละขั้น ครบทุกคำทุกบทในตำรา ถึงจะได้ฉายาขั้นนั้น'}),
    ...steps.map(x=>{ const now=goal && goal.t===x.T.t, got=P.tier>=x.T.t;
      return el('div',{class:'mgstep'+(now?' now':'')+(got?' got':'')},
        el('b',{}, el('span',{'aria-hidden':'true',text:x.T.e+' '}), el('span',{text:x.T.t===1?'ขั้น 1 · ✓ ผ่าน':x.T.t===2?'ขั้น 2 · ★ ได้ดาว':'ขั้น 3 · 🏯 จำได้นาน'}), got ? el('em',{text:' ได้แล้ว'}) : null),
        el('ul',{}, ...x.lines.map(t=>el('li',{text:t}))),
        !got ? x.btn() : null); }));
  return el('details',{class:'mgwrap', ...(first ? { open:'' } : {})}, el('summary',{text:'🧭 วิธีเก็บแต่ละขั้น'}), body);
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
      return el('button',{type:'button',class:'mcard'+(P.tier===3?' done':''),onclick:()=>{ MAN.open=x.cat.id; MAN.lv=null; renderManuals(); window.scrollTo(0,0); }},
        el('span',{class:'mce','aria-hidden':'true',text:x.cat.emoji||'📘'}),
        el('b',{'data-noi18n':'',text:(focusIds().includes('cat:'+x.cat.id) ? '🎯 ' : '')+catName(x.cat)}),
        el('small',{text:`${x.chapters.length} บท · ${P.n} คำ`}),
        (()=>{ const I=manualInfo(x); return el('span',{class:'msample','data-noi18n':'',text:[I.levels[0], I.sample.slice(0,3).join(', ')].filter(Boolean).join(' · ')}); })(),
        el('span',{class:'mstep'+(T?' got':'')}, T ? el('span',{'data-noi18n':'',text:titleName(x.cat.id+':'+P.tier)}) : el('span',{text:P.passed ? `ฝึกแล้ว ${P.passed}/${P.n} คำ` : 'ยังไม่เริ่ม'})),
        P.passed ? levelDots(P.ch) : null,
        el('span',{class:'msteps','aria-hidden':'true'}, ...TIERS.map(t=>el('i',{class:P.tier>=t.t?'on':''}))));
    })));
}
function manualDetail(v, m){
  const P=manualProg(m), goal=TIERS[P.tier] || null;      // the next step (null: all three done)
  const next=nextChapter(P, goal);
  v.append(el('button',{type:'button',class:'linkbtn mback',onclick:()=>{ MAN.open=null; renderManuals(); }}, '← ', el('span',{text:'ตำราทั้งหมด'})),
    el('div',{class:'mhead'}, el('span',{class:'mce','aria-hidden':'true',text:m.cat.emoji||'📘'}),
      el('div',{class:'grow'}, el('h3',{'data-noi18n':'',text:catName(m.cat)}), el('small',{text:`${m.chapters.length} บท · ${P.n} คำ`}))));
  const fid='cat:'+m.cat.id, fb=el('button',{type:'button',class:'mfocus'}), paintF=()=>{ const on=focusIds().includes(fid); fb.classList.toggle('on',on); fb.setAttribute('aria-pressed',String(on)); fb.textContent=on ? '🎯 กำลังฝึกเล่มนี้ ✓' : '🎯 เลือกฝึกเล่มนี้'; };
  fb.addEventListener('click',()=>{ const on=toggleFocus(fid); paintF(); toast(on ? 'หน้าแรกและการทบทวนจะเหลือเฉพาะที่เลือก' : 'เอาออกจากที่กำลังฝึกแล้ว'); });
  paintF(); v.append(fb);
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
  })), guideBox(m, P, goal));
  if(next){
    const go=el('button',{class:'primary mgo'}, '▶ ', el('span',{text: next.sid ? 'ฝึกต่อ' : 'เริ่มบท'}), ' ', el('span',{'data-noi18n':'',text:next.g.title}));
    go.addEventListener('click',async()=>{ go.disabled=true; await practise(next.g, next.sid ? goal.mode : 'learn'); go.disabled=false; });
    v.append(el('div',{class:'row mnext'}, go));
  } else v.append(el('p',{class:'mdone',text:'🏯 สำเร็จวิชาครบทั้ง 3 ขั้นแล้ว!'}));
  // chapters: the ones begun and not through this step first (practised last on top), then the rest in order
  const list=P.ch.map((c,i)=>({ c, i })), open=goal ? list.filter(x=>x.c.sid && x.c[goal.k]<x.c.n).sort((a,b)=>(recent[b.c.sid]||0)-(recent[a.c.sid]||0)) : [];
  const rowOf=({ c, i })=>{
      const b=el('button',{class:'mch'+(c.sid?'':' new')}, c.sid ? '▶ ฝึก' : '➕ เริ่ม');
      b.addEventListener('click',async()=>{ b.disabled=true; await practise(c.g, c.sid ? 'quiz' : 'learn'); b.disabled=false; });
      return el('div',{class:'mrow lv'+c.lv},
        el('span',{class:'mno',text:String(i+1)}),
        el('div',{class:'grow'}, el('b',{'data-noi18n':'',text:c.g.title}),
          el('span',{class:'mlv'}, levelBadge(c.lv), c.passed ? el('span',{class:'pbar lv'+c.lv}, el('i',{style:`width:${c.pct}%`})) : null, c.passed ? el('b',{class:'mpct','data-noi18n':'',text:c.pct+'%'}) : null, c.due ? el('span',{class:'mdue',text:`🔁 ถึงรอบ ${c.due} คำ`}) : null),
          el('small',{text: c.sid ? `✓ ผ่าน ${c.passed}/${c.n} · ★ ดาว ${c.stars}/${c.n} · 🏯 จำได้ ${c.kept}/${c.n}` : `${c.n} คำ`})),
        b);
  };
  // how many chapters at each level; a tap shows only those
  const cnt=SURE.map((L,k)=>P.ch.filter(c=>c.lv===k).length); if(MAN.lv!=null && !cnt[MAN.lv]) MAN.lv=null;
  const pick=k=>{ MAN.lv=k; const y=window.scrollY; renderManuals(); window.scrollTo(0,y); };
  if(P.ch.length>1 && started) v.append(el('div',{class:'fchips mlevels',role:'group','aria-label':'ดูตามความแม่น'},
      el('button',{type:'button',class:MAN.lv==null?'on':'','aria-pressed':String(MAN.lv==null),onclick:()=>pick(null)}, el('span',{text:'ทั้งหมด'}), el('span',{class:'n',text:String(P.ch.length)})),
      ...[2,1,3,4,0].filter(k=>cnt[k]).map(k=>el('button',{type:'button',class:MAN.lv===k?'on':'','data-lv':String(k),'aria-pressed':String(MAN.lv===k),onclick:()=>pick(MAN.lv===k ? null : k)}, el('span',{'aria-hidden':'true',text:SURE[k].e+' '}), el('span',{text:SURE[k].t}), el('span',{class:'n',text:String(cnt[k])})))),
    el('p',{class:'note small',text:'🟡 ผ่านครบแต่ยังมีคำที่ใช้ตัวช่วย · 🟢 ได้ ★ ครบทุกคำ · 🏯 ตอบถูกในรอบทบทวน 7 วันครบ'}));
  if(MAN.lv!=null){ v.append(el('div',{class:'mchapters'}, ...list.filter(x=>x.c.lv===MAN.lv).map(rowOf))); return; }
  const split=open.length>0 && open.length<list.length && list.length>5;   // a short manual stays one list
  if(split) v.append(el('h3',{class:'psub',text:`ฝึกค้างไว้ (${open.length})`}), el('div',{class:'mchapters mopen'}, ...open.map(rowOf)));
  v.append(el('h3',{class:'psub',text:'บทในตำรา'}), el('div',{class:'mchapters'}, ...(split ? list.filter(x=>!open.includes(x)) : list).map(rowOf)));
}

export { MAN, manualProg, manuals, manualTile, nextChapter, practise, renderManuals, TIERS, titleCheckSoon, titleName, titleSendSoon, titleShown, titleTag };
