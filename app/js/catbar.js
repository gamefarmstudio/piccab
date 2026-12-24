// Piccab — the set being practised, under the mode tabs: its level in colour (level.js), a %, what is left; and under it
// one dot for each set of the same category, so the learner sees which are known and which are not. In the sentence game
// the % is the set's sentences got with ★.
import { $, el, S, scene, toast } from './core.js';
import { goHome } from './scene.js';
import { sentBest, sentencesOf } from './sentence.js';
import { GAL, loadGallery } from './gallery.js';
import { levelBadge, levelDots, setLevel, sureCount } from './level.js';
import { MAN, manualProg, manuals } from './manuals.js';
import { FOCUS_MINE, groupEmoji, groupName, groupOf } from './focus.js';

var CATB={ key:'', pct:0, lv:0 };
const sentBestOf=sid=>sid ? Math.max((sentBest[sid]||{}).stars||0, (sentBest[sid+':2']||{}).stars||0) : 0;
function setStats(){
  const sc=scene(), L=setLevel(sc);
  if(S.mode!=='sent') return { ...L, sent:false };
  const n=sentencesOf(sc).length, d=Math.min(sentBestOf(sc.id), n);
  return { sent:true, n, d, pct: !n ? 0 : d>=n ? 100 : Math.floor(d/n*100), lv: !d ? 0 : d>=n ? 3 : 1 };
}
function noteOf(s){
  if(s.sent) return s.pct===100 ? '🏆 ได้ ★ ครบทุกประโยคแล้ว!' : `ได้ ★ ${s.d}/${s.n} ประโยค · เหลืออีก ${s.n-s.d}`;
  if(s.lv===4) return '🏯 จำได้ครบทุกคำแล้ว!';
  if(s.lv===3) return `★ ครบ ${s.n} คำ · ทบทวนตามรอบให้จำได้นาน`;
  if(s.lv===2) return `ผ่านครบแล้ว · เหลือเก็บ ★ อีก ${s.n-s.stars} คำ`;
  return `ผ่าน ${s.passed}/${s.n} คำ · ★ ${s.stars}/${s.n}`;
}
function renderCatBar(){
  const box=$('#catbar'); if(!box) return;
  if(S.view!=='play' || S.editing){ box.hidden=true; return; }
  const sc=scene(), id=S.lang==='en' ? groupOf(sc) : FOCUS_MINE;
  if(!GAL.data && !GAL.busy && navigator.onLine!==false && id!==FOCUS_MINE) loadGallery();   // galViews draws this again
  const s=setStats(); box.hidden=!s.n; if(!s.n) return;
  const key=sc.id+'|'+S.lang+(s.sent?'|s':''), same=CATB.key===key, up=same && s.pct>CATB.pct, was=CATB.pct, wasLv=CATB.lv;
  CATB={ key, pct:s.pct, lv:s.lv };
  const bar=el('span',{class:'pbar lv'+s.lv,role:'progressbar','aria-valuemin':'0','aria-valuemax':'100','aria-valuenow':String(s.pct),'aria-label':'ความคืบหน้าของชุดนี้'}, el('i')); bar.firstChild.style.width=(same ? was : s.pct)+'%';
  const m=id.startsWith('cat:') && (manuals()||[]).find(x=>'cat:'+x.cat.id===id), ch=m ? manualProg(m).ch : [];
  box.replaceChildren(
    el('div',{class:'cbtop'}, el('b',{class:'cbname',text: s.sent ? 'ประโยคชุดนี้' : 'ชุดนี้'}), s.sent ? null : levelBadge(s.lv), bar, el('b',{class:'cbpct'+(up?' up':''),'data-noi18n':'',text:s.pct+'%'})),
    el('small',{class:'cbnote',text:noteOf(s)}),
    ...(ch.length>1 ? [el('button',{type:'button',class:'cbcat',title:'ดูทุกชุดในหมวดนี้',onclick:()=>{ MAN.open=m.cat.id; MAN.lv=null; goHome('manuals'); }},
      el('span',{class:'cbcn','data-noi18n':'',text:groupEmoji(id)+' '+groupName(id)}), el('span',{text:`แม่นแล้ว ${sureCount(ch)}/${ch.length} ชุด`}), levelDots(ch, sc.id))] : []));
  if(same && s.pct!==was) requestAnimationFrame(()=>{ bar.firstChild.style.width=s.pct+'%'; });
  if(same && s.lv>wasLv){ const left=s.n-(s.stars||0);
    const t=s.sent ? (s.lv===3 ? '🏆 ได้ ★ ครบทุกประโยคแล้ว!' : '') : s.lv===4 ? '🏯 ชุดนี้จำได้นานแล้ว!' : s.lv===3 ? '🟢 ชุดนี้แม่นแล้ว!' : s.lv===2 ? `🟡 ผ่านครบแล้ว เก็บ ★ อีก ${left} คำ ชุดนี้จะแม่น` : '';
    if(t) setTimeout(()=>toast(t, 3500), 1600); }
}

export { renderCatBar };
