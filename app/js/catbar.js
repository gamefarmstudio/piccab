// Piccab — how far the whole category is, shown while practising one of its chapters (under the mode tabs): a bar, a
// percentage and what is left. In the sentence game it counts sentences got with ★, in the other modes words passed.
// A scene that is not from the library (or practised in another language) shows its own numbers.
import { $, el, S, scene, toast } from './core.js';
import { progOf } from './scene.js';
import { sentBest, sentencesOf } from './sentence.js';
import { GAL, galMine, loadGallery } from './gallery.js';
import { manualProg, manuals } from './manuals.js';
import { FOCUS_MINE, groupEmoji, groupName, groupOf } from './focus.js';

var CATB={ key:'', pct:0 };
const catPct=(d,n)=>!n ? 0 : d>=n ? 100 : Math.min(99, Math.max(d ? 1 : 0, Math.floor(d/n*100)));
const sentBestOf=sid=>sid ? Math.max((sentBest[sid]||{}).stars||0, (sentBest[sid+':2']||{}).stars||0) : 0;
// { id: the category or '' (this scene only), d, n, hd, hn: this chapter, sent }
function catStats(){
  const sc=scene(), sent=S.mode==='sent', id=S.lang==='en' ? groupOf(sc) : FOCUS_MINE;
  const own=sent ? sentencesOf(sc).length : 0, p=progOf(sc), here=sent ? { hd:Math.min(sentBestOf(sc.id), own), hn:own } : { hd:p.d, hn:p.n };
  const m=id.startsWith('cat:') && (manuals()||[]).find(x=>'cat:'+x.cat.id===id);
  if(!m) return { id:'', d:here.hd, n:here.hn, sent, ...here };
  if(!sent){ const P=manualProg(m); return { id, d:P.passed, n:P.n, sent, ...here }; }
  let d=0, n=0; for(const g of m.chapters){ const k=g.sentence_count||0; n+=k; d+=Math.min(k, sentBestOf(galMine(g.id))); }
  return { id, d, n, sent, ...here };
}
function renderCatBar(){
  const box=$('#catbar'); if(!box) return;
  if(S.view!=='play' || S.editing){ box.hidden=true; return; }
  if(!GAL.data && !GAL.busy && navigator.onLine!==false && S.lang==='en' && groupOf(scene())!==FOCUS_MINE) loadGallery();   // galViews draws this again
  const s=catStats(); box.hidden=!s.n; if(!s.n) return;
  const pct=catPct(s.d,s.n), left=s.n-s.d, key=(s.id||scene().id)+(s.sent?':s':''), up=CATB.key===key && pct>CATB.pct, was=CATB.pct;
  const bar=el('span',{class:'pbar',role:'progressbar','aria-valuemin':'0','aria-valuemax':'100','aria-valuenow':String(pct),'aria-label':'ความคืบหน้า'}, el('i')); bar.firstChild.style.width=(CATB.key===key ? was : pct)+'%';
  box.classList.toggle('full', pct===100);
  box.replaceChildren(
    el('div',{class:'cbtop'}, el('b',{class:'cbname'}, s.id ? el('span',{'data-noi18n':'',text:groupEmoji(s.id)+' '+groupName(s.id)}) : el('span',{text:'ฉากนี้'})), bar, el('b',{class:'cbpct'+(up?' up':''),'data-noi18n':'',text:pct+'%'})),
    el('small',{class:'cbnote'},
      el('span',{text: pct===100 ? '🏆 ครบทั้งหมดแล้ว!' : s.sent ? `ได้ ★ ${s.d}/${s.n} ประโยค · เหลืออีก ${left}` : `ผ่าน ${s.d}/${s.n} คำ · เหลืออีก ${left}`}),
      s.id ? el('span',{text:` · บทนี้ ${s.hd}/${s.hn}`}) : null));
  if(up) requestAnimationFrame(()=>{ bar.firstChild.style.width=pct+'%'; });
  if(up && s.id){ const at=[100,75,50,25].find(x=>was<x && pct>=x), name=groupName(s.id);
    if(at) setTimeout(()=>toast(at===100 ? `🏆 ครบ 100% แล้ว: ${name}` : at===50 ? `🎉 มาครึ่งทางแล้ว: ${name}` : `👏 ถึง ${at}% แล้ว: ${name}`, 3500), 1600); }
  CATB={ key, pct };
}

export { renderCatBar };
