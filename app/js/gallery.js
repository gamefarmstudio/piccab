// Piccab — Picture library (คลังภาพ): ready-made scenes, and their admin tab.
import { G, $, el, ic, progress, S, scenes, store, tally, toast, UI } from './core.js';
import { forgetSceneLocal, imgSaved, saveProg, saveScenes } from './progress.js';
import { ask, closeModal, goHome, openModal, openScene } from './scene.js';
import { LIB, renderGallery, renderHome } from './home.js';
import { SENT } from './sentence.js';
import { ADM, adminApi } from './admin.js';
import { renderPath, stageLabel } from './path.js';
import { levelBadge, setLevel } from './level.js';
import { renderCatBar } from './catbar.js';
import { blobToDataUrl } from './share.js';
import { saveSyncMem, SYNC, syncDeleted } from './sync.js';

// ---------- picture library (คลังภาพ): ready-made scenes made by the Piccab team, free to add (no AI credits) ----------
var GAL={ data:null, busy:false, cat:'all' };   // var + function declarations: renderLibrary() may run before this part of the script
var GAL_LV={ beginner:'เริ่มต้น', intermediate:'กลาง', advanced:'สูง' };
var galAdded=store.get('pv-gal',{})||{};        // library scene id → my scene id
var galEdits=store.get('pv-gal-edit',{})||{};   // (admin) my scene id → library scene id it is an editing copy of
function galImg(g, thumb){ return `/g/${g.id}${thumb?'-t':''}.webp?v=${g.img_ver}`; }
function catName(c){ return UI==='en' ? c.name_en : c.name_th; }
// my copy of a library scene: the list on this device, else (added on another device) the copy that says so (meta.gal),
// the one practised most when there are more
function galMine(gid){
  const all=scenes(), sid=galAdded[gid]; if(sid && all.some(x=>x.id===sid)) return sid;
  const done=id=>Object.keys((progress[id]||{}).done||{}).length;
  const c=all.filter(x=>x.meta && x.meta.gal===gid && !galEdits[x.id]).sort((a,b)=>done(b.id)-done(a.id))[0];
  return c ? c.id : null;
}
// Library scenes that were in twice and are now one (g.was: the hidden ones): a copy of a hidden one becomes the copy of the
// scene that stayed. With copies of both, what was passed in one counts in the other too; no scene of the learner's is removed.
function galMoveCopies(){
  let n=0;
  for(const g of (GAL.data && GAL.data.scenes)||[]) for(const old of Array.isArray(g.was) ? g.was : []){
    const from=galMine(old); if(!from || (S.view==='play' && S.sceneId===from)) continue;
    const sc=scenes().find(x=>x.id===from), to=galMine(g.id);
    if(to && to!==from){
      if(g.img_ver && galVer[to]!==g.img_ver) continue;                      // my copy of the one that stayed has not taken its new words yet: after that
      galAddProg(sc, scenes().find(x=>x.id===to));
    }
    else { galAdded[g.id]=from; delete galVer[from]; }
    delete galAdded[old];
    const { gv, ...meta }=sc.meta||{}; sc.meta={ ...meta, gal:g.id };
    n++;
  }
  if(n){ store.set('pv-gal',galAdded); store.set('pv-galv',galVer); saveScenes(); saveProg(); }
  return n;
}
function galAddProg(a, b){                      // progress keys: the item id, or id@de for another language
  const A=progress[a.id]; if(!A) return;
  const word=it=>String(it && it.word || '').toLowerCase(), id={}, step=v=>v && typeof v==='object' ? v.b|0 : v ? 1 : 0;
  for(const [k,it] of Object.entries(b.items||{})) id[word(it)]=k;
  const B=progress[b.id]||(progress[b.id]={ done:{}, star:{} }); B.done=B.done||{}; B.star=B.star||{};
  const to=k=>{ const [x,lang]=k.split('@'), y=id[word((a.items||{})[x])]; return y ? y+(lang ? '@'+lang : '') : null; };
  for(const [k,v] of Object.entries(A.done||{})){ const y=to(k); if(y && step(v)>step(B.done[y])) B.done[y]=v && typeof v==='object' ? { ...v } : v; }
  for(const [k,v] of Object.entries(A.star||{})){ const y=to(k); if(y && v) B.star[y]=v; }
}
function galEditOf(sid){ return galEdits[sid] && scenes().some(x=>x.id===sid) ? galEdits[sid] : null; }
async function loadGallery(force){
  if(GAL.busy || (GAL.data && !force)) return;
  GAL.busy=true;
  const r=await fetch('/api/gallery').then(x=>x.ok?x.json():null).catch(()=>null);
  GAL.busy=false; GAL.data=r && Array.isArray(r.scenes) ? r : { categories:[], scenes:[], offline:!r };
  galViews();
  if(r) galRefreshCopies();
}
function galViews(){
  if(S.view==='library') renderPicLib(); else if(S.view==='path') renderPath(); else if(S.view==='home') renderHome();
  else if(S.view==='play') renderCatBar();
  else if(S.view==='manuals' || S.view==='journey' || S.view==='class') renderGallery();   // 📜 manuals, and the titles (ฉายา) shown by names
}
// 🔄 A library scene changed after you added it (more words, a new picture, e.g. two chapters made one): your copy takes
// the new version. Words you had keep their item ids, so their progress (✓ ★ and reviews) stays.
// pv-galv: my scene id → the picture version this device has, so each device fetches the new picture once.
var galVer=store.get('pv-galv',{})||{};
var galRefreshing=false;
async function galRefreshCopies(){
  if(galRefreshing || !GAL.data || GAL.data.offline) return;
  let moved=galMoveCopies();
  galRefreshing=true;
  let n=0;
  try{
    for(const g of GAL.data.scenes||[]){
      const sid=galMine(g.id), sc=sid && scenes().find(x=>x.id===sid);
      if(!sc || !g.img_ver || galVer[sid]===g.img_ver) continue;
      if(S.view==='play' && S.sceneId===sid) continue;                       // not while it is being played: next time
      const have=new Set(Object.values(sc.items||{}).map(it=>String(it.word||'').toLowerCase()));
      const more=Array.isArray(g.wl) && g.wl.some(([w])=>!have.has(String(w).toLowerCase()));
      if(!(sc.meta && sc.meta.gv) && !more){ galVer[sid]=g.img_ver; continue; }   // added before versions were kept, and nothing new
      if(await galRefreshCopy(g, sc).catch(()=>false)) n++;
    }
  } finally { galRefreshing=false; store.set('pv-galv', galVer); }
  if(n) saveScenes();
  moved+=galMoveCopies();                                                     // those that waited for the new words
  if(!n){ if(moved) galViews(); return; }
  saveScenes();
  toast(`อัปเดตฉากจากคลังภาพแล้ว ${n} ฉาก`, 3000);
  galViews();
}
async function galRefreshCopy(g, sc){
  const full=await fetch('/api/gallery/'+g.id).then(x=>x.ok?x.json():null).catch(()=>null);
  if(!full || !full.items || full.img_ver!==g.img_ver) return false;         // the list is older than the scene: next load
  const res=await fetch(galImg(g)); if(!res.ok) return false;
  const img=await blobToDataUrl(await res.blob());
  const old={};
  for(const [id,it] of Object.entries(sc.items||{})){ const k=String(it && it.word || '').toLowerCase(); if(k && !(k in old)) old[k]=id; }
  const items={};
  for(const [id,it] of Object.entries(full.items)){ const keep=old[String(it && it.word || '').toLowerCase()]; items[keep && !(keep in items) ? keep : id]=JSON.parse(JSON.stringify(it)); }
  Object.assign(sc, { w:full.w, h:full.h, items, img });
  sc.meta={ ...(sc.meta||{}), gal:g.id, gv:g.img_ver };
  imgSaved.delete(sc.id);                                                      // keep the new picture on this device
  if(SYNC.mem && SYNC.mem.img && SYNC.mem.img[sc.id]){ delete SYNC.mem.img[sc.id]; saveSyncMem(); }   // and in the cloud, with the next sync
  if(SENT && SENT.cache) delete SENT.cache[g.id];                              // its sentences again too
  galVer[sc.id]=g.img_ver;
  return true;
}
function renderPicLib(){
  const box=$('#galBox'); if(!box) return;
  box.innerHTML='';
  if(LIB.f!=='all') return;
  if(!GAL.data){ loadGallery(); return; }
  const cats=GAL.data.categories||[], list=GAL.data.scenes||[];
  if(!list.length) return;                         // nothing published yet (or offline)
  const q=LIB.q.trim().toLowerCase(), n={};
  list.forEach(g=>{ n[g.category]=(n[g.category]||0)+1; });
  if(GAL.cat!=='all' && !n[GAL.cat]) GAL.cat='all';
  const vis=list.filter(g=>(GAL.cat==='all' || g.category===GAL.cat) && (!q || g.title.toLowerCase().includes(q) || String(g.title_th||'').toLowerCase().includes(q)));
  const chip=(id,label,k)=>el('button',{type:'button',class:GAL.cat===id?'on':'',onclick:()=>{ GAL.cat=id; renderPicLib(); }}, label, el('span',{class:'n',text:String(k)}));
  box.append(
    el('div',{class:'ghead lh galhead'}, el('div',{}, el('h2',{}, ic('photo_library'), 'คลังภาพ Piccab'), el('p',{text:`ฉากพร้อมคำศัพท์ ${list.length} ฉาก · เก็บเข้าคลังของคุณได้ฟรี ไม่ใช้เครดิต AI`})),
      el('button',{type:'button',class:'linkbtn pathlink',onclick:()=>goHome('path')}, ic('auto_stories'), 'ดูตามระดับชั้น')),
    el('div',{class:'fchips galcats',role:'group','aria-label':'หมวด'}, chip('all', el('span',{text:'ทั้งหมด'}), list.length),
      ...cats.filter(c=>n[c.id]).map(c=>chip(c.id, el('span',{'data-noi18n':'',text:`${c.emoji} ${catName(c)}`}), n[c.id]))),
    vis.length ? el('div',{class:'libgrid galgrid'}, ...vis.map(galCard)) : el('p',{class:'libempty',text:'ไม่พบฉากในคลังภาพที่ตรงกับคำค้น'}));
}
function galCard(g){
  const mine=galMine(g.id), own=mine && scenes().find(x=>x.id===mine), L=own ? setLevel(own,'en') : null;
  return el('button',{class:'card lcard galcard',onclick:()=>openGalleryScene(g),'aria-label':'ดูฉาก '+g.title},
    el('div',{class:'thumb'+(g.cards?' sheet':'')}, el('img',{alt:'',loading:'lazy',src:galImg(g,true)}),
      mine ? el('span',{class:'own mine',title:'เก็บแล้ว'}, ic('check_circle-fill')) : null,
      el('span',{class:'cnts'},
        g.sentence_count ? el('span',{class:'cnt sent',title:`${g.sentence_count} ประโยค · เล่นเกมแต่งประโยคได้`}, '💬 ', String(g.sentence_count)) : null,
        el('span',{class:'cnt',title:`${g.word_count} คำ`}, ic('sell-fill'), String(g.word_count)))),
    el('div',{class:'cbody'}, el('b',{text:g.title}),
      el('div',{class:'meta2'}, UI==='en' ? null : el('span',{'data-noi18n':'',text:g.title_th||''}), el('span',{class:'lv','data-noi18n':'',text:stageLabel(g)})),
      own && L.passed ? el('div',{class:'glv'}, levelBadge(L.lv), el('span',{class:'mpct','data-noi18n':'',text:L.pct+'%'})) : null));
}
function openGalleryScene(g){
  const mine=galMine(g.id), cat=((GAL.data&&GAL.data.categories)||[]).find(c=>c.id===g.category);
  let full=null;
  openModal(m=>{
    m.classList.add('wide');
    const go=el('button',{class:'primary',text: mine ? '▶ เปิด' : '➕ เก็บเข้าคลังแล้วเริ่มเรียน'});
    const words=el('div',{class:'galwords'}, el('span',{class:'note small',text:'กำลังโหลดคำศัพท์…'}));
    fetch('/api/gallery/'+g.id).then(x=>x.ok?x.json():null).catch(()=>null).then(r=>{
      full=r; words.replaceChildren(...(r ? Object.values(r.items||{}).map(it=>el('span',{class:'pill','data-noi18n':'',text:it.word})) : [el('span',{class:'note small',text:'โหลดคำศัพท์ไม่สำเร็จ'})]));
    });
    go.addEventListener('click',async()=>{
      if(mine){ closeModal(); openScene(mine,'learn'); return; }
      go.disabled=true; go.textContent='กำลังเก็บ…';
      try{ const sid=await addGalleryScene(g, full); closeModal(); toast('เก็บฉากเข้าคลังแล้ว ✓'); openScene(sid,'learn'); }
      catch(e){ go.disabled=false; go.textContent='➕ ลองอีกครั้ง'; toast('เก็บไม่สำเร็จ ตรวจอินเทอร์เน็ตแล้วลองใหม่'); }
    });
    m.append(el('div',{class:'pv-head'},
        el('div',{}, el('h3',{'data-noi18n':'',text:g.title+(g.title_th && UI!=='en' ? ' · '+g.title_th : '')}),
          el('div',{class:'meta'}, cat ? el('span',{'data-noi18n':'',text:`${cat.emoji} ${catName(cat)} · `}) : null, el('span',{text:`${g.word_count} คำศัพท์ · `}), el('span',{'data-noi18n':'',text:stageLabel(g)}),
            g.sentence_count ? el('span',{text:` · ${g.sentence_count} ประโยค`}) : null)),
        el('button',{class:'x','aria-label':'ปิด',text:'✕',onclick:closeModal})),
      el('div',{class:'pv-fig sharefig'}, el('img',{alt:'',src:galImg(g)})),
      words,
      el('div',{class:'row'}, el('span',{class:'sp'}), el('button',{text:'ไว้ทีหลัง',onclick:closeModal}), go),
      el('p',{class:'note small',text:'ภาพสร้างด้วย AI · แก้ไขสำเนาของคุณได้ ไม่กระทบคนอื่น'}));
  });
}
async function galCopy(g, full, name){
  if(!full) full=await fetch('/api/gallery/'+g.id).then(x=>x.ok?x.json():null).catch(()=>null);
  if(!full) throw new Error('scene');
  const res=await fetch(galImg(g)); if(!res.ok) throw new Error('picture');
  const img=await blobToDataUrl(await res.blob());
  const sc={ id:'s'+Date.now().toString(36)+Math.random().toString(36).slice(2,5), name:String(name||full.title).slice(0,50), w:full.w, h:full.h, items:JSON.parse(JSON.stringify(full.items||{})), img, meta:{ gal:g.id, ...(g.img_ver ? { gv:g.img_ver } : {}) } };
  G.customs.push(sc); saveScenes();
  if(g.img_ver){ galVer[sc.id]=g.img_ver; store.set('pv-galv', galVer); }
  return sc.id;
}
async function addGalleryScene(g, full){
  const sid=await galCopy(g, full);
  galAdded[g.id]=sid; store.set('pv-gal',galAdded); tally('gallery_add');
  return sid;
}

// The editing copy is only a tool: once its boxes are sent (or dropped) it is removed and the admin page comes back.
function galDropCopy(sid){
  const i=G.customs.findIndex(x=>x.id===sid); if(i<0) return;
  const sc=G.customs[i]; G.customs.splice(i,1); delete progress[sid]; forgetSceneLocal(sid);
  if(typeof syncDeleted==='function') syncDeleted(sc);
  delete galEdits[sid]; store.set('pv-gal-edit',galEdits); saveScenes(); saveProg();
}
function galBackToAdmin(){ ADM.tab='gallery'; ADM.gal=null; GAL.data=null; S.editing=false; G.selId=null; goHome('admin'); }
async function galPushEdit(sid, back){
  const sc=scenes().find(x=>x.id===sid), gid=galEdits[sid]; if(!sc || !gid) return false;
  if(S.editing) saveScenes();
  const r=await adminApi('PATCH','/gallery/'+gid,{ items:sc.items, w:sc.w, h:sc.h }).catch(()=>({ok:false}));
  toast(r.ok ? 'บันทึกเข้าคลังภาพแล้ว ✓' : 'บันทึกไม่สำเร็จ ลองอีกครั้ง');
  if(!r.ok) return false;
  galDropCopy(sid);
  if(back || S.view==='admin') galBackToAdmin(); else { ADM.gal=null; GAL.data=null; }
  return true;
}
function galEditBar(){
  const bar=$('#galEditBar'); if(!bar) return;
  const gid=S.view==='play' ? galEditOf(S.sceneId) : null;
  bar.hidden=!gid; if(!gid) return;
  const g=ADM.gal && ADM.gal.scenes && ADM.gal.scenes.find(x=>x.id===gid);
  const save=el('button',{class:'primary',text:'⬆️ บันทึกเข้าคลังภาพ แล้วกลับ'});
  save.addEventListener('click',async()=>{ save.disabled=true; if(!await galPushEdit(S.sceneId, true)) save.disabled=false; });
  bar.replaceChildren(el('span',{class:'tt'}, ic('photo_library'), el('b',{text:'กำลังแก้ฉากในคลังภาพ'}), g ? el('span',{'data-noi18n':'',text:' · '+g.title}) : null),
    el('span',{class:'sp'}),
    el('button',{text:'ยกเลิก กลับหน้าดูแลระบบ',onclick:async()=>{ if(!await ask('ทิ้งการแก้ไขนี้แล้วกลับหน้าดูแลระบบ?','ทิ้งการแก้ไข')) return; galDropCopy(S.sceneId); galBackToAdmin(); }}),
    save);
}

export { addGalleryScene, catName, GAL, galAdded, galCard, galCopy, galEditBar, galEditOf, galEdits, galImg, galMine, galPushEdit, loadGallery, renderPicLib };
