// Piccab — how well a set (one scene or chapter) is known, as one of five levels with its own colour, the same everywhere:
// ⚪ not begun · 🟠 practising · 🟡 every word passed but some without ★ · 🟢 ★ on every word (typed or said without help)
// · 🏯 every word kept through its 7-day review. The % counts a passed word as half and a ★ word as whole, so 100% = 🟢.
import { el, pk, progress, S } from './core.js';
import { dayNo, srsOf } from './progress.js';

const KEPT_STEP=4;   // the spaced-repetition step after the 7-day review was answered right (1 → 3 → 7 → 14 days)
const SURE=[
  { e:'⚪', t:'ยังไม่เริ่ม' }, { e:'🟠', t:'กำลังฝึก' }, { e:'🟡', t:'ยังไม่แม่น' }, { e:'🟢', t:'แม่นแล้ว' }, { e:'🏯', t:'จำได้นาน' }];
// c: { n, passed, stars, kept } → its level and %
function levelOf(c){
  const n=c.n||0, lv=!n || !c.passed ? 0 : c.passed<n ? 1 : c.stars<n ? 2 : c.kept<n ? 3 : 4, half=c.passed+Math.min(c.stars,c.passed);
  return { lv, pct: !n ? 0 : lv>=3 ? 100 : Math.min(99, Math.floor(half/(2*n)*100)) };
}
// the words of a scene in the language given (else the one being practised): counts, how many are due for review, level, %
function setLevel(sc, lang){
  const p=progress[sc.id]||{}, its=sc.items||{}, ids=Object.keys(its).filter(i=>its[i] && its[i].word), t=dayNo();
  const c={ n:ids.length, passed:0, stars:0, kept:0, due:0 };
  for(const i of ids){ const k=pk(i, lang||S.lang);
    if(p.done && p.done[k]){ c.passed++; const r=srsOf(sc.id,k); if(r && !r.legacy && r.b>=KEPT_STEP) c.kept++; if(r && r.d<=t) c.due++; }
    if(p.star && p.star[k]) c.stars++; }
  return { ...c, ...levelOf(c) };
}
const levelBadge=lv=>el('span',{class:'lvb lv'+lv}, el('span',{'aria-hidden':'true',text:SURE[lv].e+' '}), el('span',{text:SURE[lv].t}));
// one dot for each set of a manual, in its colour (at: the set on screen)
const levelDots=(list, at)=>el('span',{class:'lvdots','aria-hidden':'true'}, ...list.map(c=>el('i',{class:'lv'+c.lv+(at && c.sid===at ? ' at' : '')})));
const sureCount=list=>list.filter(c=>c.lv>=3).length;

export { levelBadge, levelDots, setLevel, SURE, sureCount };
