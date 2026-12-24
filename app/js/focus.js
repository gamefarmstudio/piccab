// Piccab — 🎯 What I'm practising: the learner picks a few groups (manuals = picture-library categories, and "my own
// scenes"). Home, the words due for review and "new words" then keep to those; nothing chosen = everything, as before.
// Kept as pv-focus { ids:['cat:idioms','mine'], at } and follows the account (🎮 game sync, the newer choice wins).
// Words of the other groups are never dropped: home still says how many are due there and can review them.
import { el, ic, scenes, store, tally, toast } from './core.js';
import { dueWords } from './progress.js';
import { closeModal, goHome, openModal, openScene, progOf } from './scene.js';
import { allWords, lastMode, recent, renderGallery } from './home.js';
import { startDueReview } from './decks.js';
import { catName, GAL, loadGallery } from './gallery.js';
import { levelDots, sureCount } from './level.js';
import { MAN, manualProg, manuals, nextChapter, practise, TIERS } from './manuals.js';
import { remindButton, remindSoon } from './remind.js';

const FOCUS_MINE='mine';
function focusIds(){ const v=store.get('pv-focus',null); return v && Array.isArray(v.ids) ? v.ids.filter(x=>x===FOCUS_MINE || /^cat:[a-z][a-z0-9-]*$/.test(x)) : []; }
function setFocus(ids){ store.set('pv-focus',{ ids:[...new Set(ids)], at:Date.now() }); remindSoon(); }
function toggleFocus(id){ const ids=focusIds(), on=!ids.includes(id); setFocus(on ? [...ids,id] : ids.filter(x=>x!==id)); return on; }

// library scene → its category, and the categories' names: kept on the device too, so this works offline
let focusMap=null, focusMapOf=null;
function libMap(){
  const D=GAL.data;
  if(D && !D.offline && (D.scenes||[]).length){
    if(focusMapOf!==D){
      const s={}, c={};
      for(const g of D.scenes){ s[g.id]=g.category; for(const x of Array.isArray(g.was) ? g.was : []) s[x]=g.category; }
      for(const x of D.categories||[]) c[x.id]={ id:x.id, name_th:x.name_th, name_en:x.name_en, emoji:x.emoji };
      focusMap={ s, c }; focusMapOf=D; store.set('pv-galcat', focusMap);
    }
    return focusMap;
  }
  if(!focusMap){ const v=store.get('pv-galcat',null); focusMap=v && v.s && v.c ? v : { s:{}, c:{} }; }
  return focusMap;
}
// the group a scene belongs to: 'cat:…' for one from the library, else 'mine' ('' = a library scene not known here yet)
function groupOf(sc){ const g=sc && sc.meta && sc.meta.gal; if(!g) return FOCUS_MINE; const c=libMap().s[g]; return c ? 'cat:'+c : ''; }
function groupName(id){ if(id===FOCUS_MINE) return null; const c=libMap().c[id.slice(4)]; return c ? catName(c) : id.slice(4); }
function groupEmoji(id){ return id===FOCUS_MINE ? '📷' : (libMap().c[id.slice(4)]||{}).emoji || '📘'; }
const groupLabel=id=>id===FOCUS_MINE ? el('span',{text:'ฉากของฉันและชุดจากครู'}) : el('span',{'data-noi18n':'',text:groupName(id)});
function scenesOf(id){ return scenes().filter(sc=>groupOf(sc)===id); }
// words of what is being practised (scope: 'focus' = the chosen groups, 'others' = the rest, 'all', or one group)
function scopeWords(scope, all){
  const W=all||allWords(), ids=scope==='all' ? [] : scope && scope!=='focus' ? [scope] : focusIds();
  if(scope==='others'){ const f=focusIds(); return W.filter(w=>!f.includes(groupOf(w.sc))); }
  if(!ids.length) return W;
  return W.filter(w=>ids.includes(groupOf(w.sc)));
}
function inFocus(sc){ const ids=focusIds(); return !ids.length || ids.includes(groupOf(sc)); }

// ---------- home ----------
// where to go on in a group: the scene practised last that still has words to pass
function lastOpen(list){ return list.filter(sc=>recent[sc.id]).sort((a,b)=>recent[b.id]-recent[a.id]).find(sc=>{ const {n,d}=progOf(sc); return n && d<n; }) || null; }
function focusRow(id, due){
  const M=id!==FOCUS_MINE && manuals(), m=M && M.find(x=>'cat:'+x.cat.id===id);
  let n=0, d=0, name='', sub='', go=null, started=true;
  if(m){
    const P=manualProg(m), goal=TIERS[P.tier]||null, next=nextChapter(P, goal);
    n=P.n; d=P.passed;
    if(next){ started=!!next.sid; name=next.g.title; sub=started ? `${goal.t===1 ? next.passed : next[goal.k]}/${next.n}`+(goal.t===2?' ★':goal.t===3?' 🏯':'') : '';
      go=()=>practise(next.g, next.sid ? goal.mode : 'learn'); }
  } else {
    const list=scenesOf(id); list.forEach(sc=>{ const p=progOf(sc); n+=p.n; d+=p.d; });
    const sc=lastOpen(list) || list.find(x=>{ const p=progOf(x); return p.n && p.d<p.n; });
    if(sc){ const p=progOf(sc); started=!!recent[sc.id]; name=sc.name; sub=`${p.d}/${p.n}`; go=()=>openScene(sc.id, lastMode[sc.id]||'learn'); }
  }
  const btn=go ? el('button',{type:'button',class:'primary fgo'}, ic('play_arrow-fill'), el('span',{text: started ? 'ฝึกต่อ' : 'เริ่มบท'})) : null;
  if(btn) btn.addEventListener('click',async()=>{ btn.disabled=true; await go(); btn.disabled=false; });
  const open=()=>{ if(m){ MAN.open=m.cat.id; goHome('manuals'); } else goHome('library'); };
  const pb=el('span',{class:'pbar'}, el('i')); pb.firstChild.style.width=(n ? Math.round(d/n*100) : 0)+'%';
  return el('div',{class:'frow','data-id':id},
    el('span',{class:'fe','aria-hidden':'true',text:groupEmoji(id)}),
    el('div',{class:'grow'},
      el('button',{type:'button',class:'fname',onclick:open}, groupLabel(id)),
      el('small',{class:'fnext'}, name ? el('span',{'data-noi18n':'',text:name}) : el('span',{text: n ? '✓ ผ่านครบแล้ว' : 'ยังไม่มีฉาก'}), sub ? el('span',{'data-noi18n':'',text:' · '+sub}) : null),
      el('span',{class:'fbar'}, pb, el('small',{text:`ผ่าน ${d}/${n} คำ`})),
      m ? el('span',{class:'fsets'}, levelDots(manualProg(m).ch), el('small',{text:`แม่นแล้ว ${sureCount(manualProg(m).ch)}/${m.chapters.length} ชุด`})) : null),
    el('div',{class:'facts'}, btn,
      due ? el('button',{type:'button',class:'fdue',title:'ทบทวนเฉพาะกลุ่มนี้',onclick:()=>startDueReview(id)}, `🔁 ถึงรอบ ${due} คำ`) : null));
}
// the section on home: the chosen groups, or (with scenes from two groups or more) an offer to choose
function focusSection(all){
  const ids=focusIds();
  if(!ids.length){
    if(new Set(scenes().filter(sc=>!sc.builtin).map(groupOf)).size<2) return null;
    return el('button',{type:'button',class:'tile fpick',onclick:openFocusPicker},
      el('span',{class:'ic','aria-hidden':'true',text:'🎯'}),
      el('span',{class:'tt'}, el('b',{text:'เลือกสิ่งที่จะฝึก'}), el('small',{text:'หน้าแรกและคำที่ถึงรอบทบทวนจะเหลือเฉพาะที่เลือก'})),
      el('span',{class:'arrow'},ic('arrow_forward')));
  }
  if(!GAL.data && !GAL.busy && navigator.onLine!==false && ids.some(x=>x!==FOCUS_MINE)) loadGallery();   // the chapters; home is drawn again when it is here
  const due={}; dueWords(all).forEach(w=>{ const g=groupOf(w.sc); due[g]=(due[g]||0)+1; });
  return el('div',{class:'focus'},
    el('div',{class:'hsec'}, el('h3',{}, el('span',{'aria-hidden':'true',text:'🎯'}), 'กำลังฝึก'),
      el('button',{type:'button',class:'linkbtn fchange',onclick:openFocusPicker,text:'เปลี่ยน'})),
    ...ids.map(id=>focusRow(id, due[id]||0)), remindButton('linkbtn fremind'));
}
// words due in the groups not chosen
function otherDue(all){
  if(!focusIds().length) return null;
  const n=dueWords(all).length-dueWords(scopeWords('focus',all)).length;
  return n>0 ? el('button',{type:'button',class:'linkbtn fother',onclick:()=>startDueReview('others')}, `กลุ่มอื่นถึงรอบอีก ${n} คำ · ทบทวนด้วย`) : null;
}
// ---------- choosing ----------
async function openFocusPicker(){
  if(!GAL.data || GAL.data.offline){ if(navigator.onLine!==false){ await loadGallery(true); } }
  const have=focusIds(), sel=new Set(have), M=manuals()||[], rows=[];
  const own=scenesOf(FOCUS_MINE); if(own.length) rows.push({ id:FOCUS_MINE, n:own.length, at:Math.max(0,...own.map(sc=>recent[sc.id]||0)), p:own.reduce((a,sc)=>{ const x=progOf(sc); return [a[0]+x.d, a[1]+x.n]; },[0,0]) });
  for(const m of M){ const id='cat:'+m.cat.id, P=manualProg(m); rows.push({ id, n:m.chapters.length, book:true, at:Math.max(0,...scenesOf(id).map(sc=>recent[sc.id]||0)), p:[P.passed,P.n] }); }
  for(const id of have) if(!rows.some(r=>r.id===id)) rows.push({ id, n:0, at:0, p:[0,0] });   // offline: what was chosen stays in the list
  rows.sort((a,b)=>b.at-a.at);                                                                 // practised lately first
  openModal(box=>{
    box.classList.add('fpickbox');
    const save=el('button',{class:'primary'}), paint=()=>{ save.textContent=sel.size ? `ฝึกที่เลือก (${sel.size})` : 'ฝึกทุกอย่าง'; };
    save.addEventListener('click',()=>{ setFocus(rows.map(r=>r.id).filter(x=>sel.has(x))); tally('focus'); closeModal();
      toast(sel.size ? '🎯 หน้าแรกและการทบทวนจะเหลือเฉพาะที่เลือก' : 'กลับมาฝึกทุกอย่างแล้ว', 3500); renderGallery(); });
    paint();
    box.append(el('h3',{text:'🎯 เลือกสิ่งที่จะฝึก'}),
      el('p',{class:'note',text:'แนะนำ 1–3 อย่าง · คำของกลุ่มอื่นและความคืบหน้ายังอยู่ครบ เปลี่ยนได้ทุกเมื่อ'}),
      el('div',{class:'flist'}, ...rows.map(r=>{
        const c=el('input',{type:'checkbox','data-id':r.id}); c.checked=sel.has(r.id);
        c.addEventListener('change',()=>{ if(c.checked) sel.add(r.id); else sel.delete(r.id); paint(); });
        return el('label',{class:'fopt'}, c, el('span',{class:'fe','aria-hidden':'true',text:groupEmoji(r.id)}),
          el('span',{class:'grow'}, el('b',{}, groupLabel(r.id)),
            el('small',{text: r.p[0] ? `ฝึกแล้ว ${r.p[0]}/${r.p[1]} คำ` : r.book ? `${r.n} บท · ${r.p[1]} คำ · ยังไม่เริ่ม` : `${r.n} ฉาก`})));
      })),
      el('div',{class:'row'}, el('button',{class:'linkbtn',text:'ไม่เลือก',onclick:()=>{ sel.clear(); box.querySelectorAll('.fopt input').forEach(i=>{ i.checked=false; }); paint(); }}),
        el('span',{class:'sp'}), el('button',{text:'ยกเลิก',onclick:closeModal}), save));
  });
}

export { FOCUS_MINE, focusIds, focusSection, groupEmoji, groupName, groupOf, inFocus, otherDue, scopeWords, toggleFocus };
