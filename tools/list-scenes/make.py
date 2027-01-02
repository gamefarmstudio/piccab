"""Make picture-library scenes from a word list (no photo needed): a picture of numbered cards that show the
Thai meaning, and a JSON file with each card's box and the example sentences.

    python3 tools/list-scenes/make.py tools/list-scenes/phrasal-verbs.json /tmp/out
    python3 tools/list-scenes/make.py tools/list-scenes/phrasal-verbs.json /tmp/out give "go 1"   # only these chapters

Then 🛡️ admin → 🖼️ คลังภาพ → นำเข้า: choose all the .jpg and .json files together ("crop": false keeps the edges).
A group with "replace": true updates the library scene of the same title in place (same id, so learners keep their
progress: their copies take the new words and picture the next time the library loads).
A word with "head" is a synonym card: the card shows the head word ("happy = ?") over the Thai meaning, and the learner
gives "word" or one of "alts" (up to 4). Its meaning is saved as "happy = มีความสุข" (synOf in app/js/core.js reads that).
With "sign": "↔" it is an antonym card: "generous ↔ ?", both meanings ("head_th" ↔ "th"), saved as "generous ↔ เห็นแก่ตัว".
With "sign": "→" it is a suffix card: "happy → ?" over the meaning of the word asked for (happiness). A group can have its own "subtitle".
With "clue" it is a fill-in card: "a ? of cows" over the meaning; the answer is the whole phrase ("a herd of cows", or just "herd" in alts).
Needs Playwright with Chrome (as for the browser tests): CHROME=/path/to/chrome.
"""
import asyncio, base64, json, os, re, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
FONTDIR = ROOT / 'public/fonts'
def font(name): return 'data:font/woff2;base64,' + base64.b64encode((FONTDIR / name).read_bytes()).decode()

PAGE = """<!doctype html><meta charset=utf-8><style>
@font-face{font-family:Sarabun;font-weight:600;src:url(F:sarabun-thai-600-normal.woff2) format('woff2');unicode-range:U+0E00-0E7F}
@font-face{font-family:Sarabun;font-weight:600;src:url(F:sarabun-latin-600-normal.woff2) format('woff2')}
@font-face{font-family:Sarabun;font-weight:700;src:url(F:sarabun-thai-700-normal.woff2) format('woff2');unicode-range:U+0E00-0E7F}
@font-face{font-family:Sarabun;font-weight:700;src:url(F:sarabun-latin-700-normal.woff2) format('woff2')}
@font-face{font-family:Fredoka;font-weight:600;src:url(F:fredoka-latin-600-normal.woff2) format('woff2')}
</style><body><script>
function rrect(x,X,Y,W,H,R){ x.beginPath(); x.moveTo(X+R,Y); x.arcTo(X+W,Y,X+W,Y+H,R); x.arcTo(X+W,Y+H,X,Y+H,R); x.arcTo(X,Y+H,X,Y,R); x.arcTo(X,Y,X+W,Y,R); x.closePath(); }
// Thai meaning on up to three lines: break at spaces outside brackets (or, if it must, after a "/" inside them),
// so the lines are about even
const THAI=new Intl.Segmenter('th', { granularity:'word' });
function lines(x, t, room, n, soft){
  const pts=[]; let depth=0;
  for(let i=0;i<t.length;i++){ const c=t[i]; if(c==='(') depth++; else if(c===')') depth--;
    if(c===' ' && !depth) pts.push([i, i+1]); else if(soft && c==='/' && depth) pts.push([i+1, i+1]); }
  if(soft){   // Thai has no spaces: also between Thai words (outside brackets), as the browser's word breaker finds them
    let dep=0, at=0;
    for(const sg of THAI.segment(t)){ const i=sg.index;
      for(; at<i; at++){ if(t[at]==='(') dep++; else if(t[at]===')') dep--; }
      if(i>0 && !dep && /[\u0E00-\u0E7F]/.test(t[i-1]) && /[\u0E00-\u0E7F]/.test(t[i]) && !pts.some(p=>p[0]===i)) pts.push([i, i]); }
    pts.sort((a,b)=>a[0]-b[0]);
  }
  let best=null;
  const tryCut=cuts=>{
    const ls=[]; let a=0; for(const [e,nx] of cuts.concat([[t.length,t.length]])){ ls.push(t.slice(a,e).trim()); a=nx; }
    if(ls.some(l=>!l) || ls.slice(0,-1).some(l=>/[=+]$/.test(l))) return;
    const w=Math.max(...ls.map(l=>x.measureText(l).width)) + ls.slice(1).filter(l=>/^[/,]/.test(l)).length*room;   // not "/ …" at the start of a line
    if(!best || w<best.w) best={ w, ls };
  };
  if(n===1) tryCut([]);
  else if(n===2) pts.forEach(p=>tryCut([p]));
  else pts.forEach((p,i)=>pts.slice(i+1).forEach(q=>tryCut([p,q])));
  return best && best.w<=room ? best.ls : null;
}
async function draw(g, sub, plus){
  await Promise.all(['600 30px Sarabun','700 30px Sarabun','600 30px Fredoka'].map(f=>document.fonts.load(f,'กขa123')));
  const pics=await Promise.all(g.words.map(w=>w.pic ? new Promise(r=>{ const i=new Image(); i.onload=()=>r(i); i.onerror=()=>r(null); i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(w.pic); }) : null));
  const words=g.words, withPics=pics.some(Boolean), W=withPics ? 1200 : 1000, pad=28, gap=18, ch=withPics ? 152 : 150, cols=2, top=128, ps=ch-28;
  const cw=(W-pad*2-gap*(cols-1))/cols, rows=Math.ceil(words.length/cols), H=top+rows*ch+(rows-1)*gap+pad;
  const c=document.createElement('canvas'); c.width=W; c.height=H; const x=c.getContext('2d');
  x.fillStyle='#fdf9f3'; x.fillRect(0,0,W,H);
  x.fillStyle='#ece3d6'; for(let yy=14;yy<H;yy+=28) for(let xx=14;xx<W;xx+=28){ x.beginPath(); x.arc(xx,yy,1.5,0,7); x.fill(); }
  // the verb these all start with
  x.textBaseline='middle'; x.textAlign='left';
  x.fillStyle='#2d2a5a'; x.font='600 64px Fredoka, sans-serif'; x.fillText(g.verb, pad+4, 62);
  const vw=x.measureText(g.verb).width;
  if(plus){ x.fillStyle='#8f84e8'; x.font='600 44px Fredoka, sans-serif'; x.fillText('+ …', pad+vw+22, 64); }   // phrasal verbs: GIVE + …
  x.fillStyle='#8a8499'; x.font='600 26px Fredoka, Sarabun, sans-serif'; x.textAlign='right'; x.fillText(sub, W-pad-4, 64);
  const SOFT=['#efeaf7','#ffe4ea','#e5f5eb','#fff3cf'], DEEP=['#5b4fc4','#d83a5c','#24a164','#b07800'], boxes=[];
  words.forEach((wd,i)=>{
    const bx=pad+(i%cols)*(cw+gap), by=top+Math.floor(i/cols)*(ch+gap), k=i%4;
    x.fillStyle='rgba(45,42,90,.07)'; rrect(x,bx,by+3,cw,ch,20); x.fill();
    x.fillStyle='#fff'; rrect(x,bx,by,cw,ch,20); x.fill(); x.strokeStyle='#efe6da'; x.lineWidth=2; x.stroke();
    x.fillStyle=SOFT[k]; x.beginPath(); x.arc(bx+44,by+ch/2,28,0,7); x.fill();
    x.fillStyle=DEEP[k]; x.font='600 27px Fredoka, Sarabun, sans-serif'; x.textAlign='center'; x.textBaseline='middle'; x.fillText(String(i+1),bx+44,by+ch/2+1);
    if(wd.star){   // often in tests
      x.font='700 17px Sarabun, sans-serif'; const s='★ ออกบ่อย', sw=x.measureText(s).width+18;
      const sx=bx+(pics[i] ? cw-ps-26 : cw-12)-sw;
      x.fillStyle='#fff3df'; rrect(x,sx,by+10,sw,26,13); x.fill();
      x.fillStyle='#b06a00'; x.fillText(s,sx+sw/2,by+24);
    }
    const pic=pics[i];                                           // 🎨 the line picture sits on the right of the card
    if(pic){ x.fillStyle='#fbf8f2'; rrect(x,bx+cw-14-ps,by+14,ps,ps,16); x.fill(); x.drawImage(pic,bx+cw-14-ps+6,by+20,ps-12,ps-12); }
    const room=pic ? cw-84-ps-40 : cw-84-28, cx=bx+84+room/2;
    let fs=36, ls=null;
    if(wd.head){   // synonyms: "happy = ?" and, under it, the meaning on one or two lines
      let hf=44; const q=` ${wd.sign||'='} ?`, mean=wd.head_th ? wd.head_th+'\u00a0↔ '+wd.th : wd.th, wide=()=>{ x.font=`600 ${hf}px Fredoka, sans-serif`; return x.measureText(wd.head+q).width; };
      while(wide()>room && hf>26) hf-=2;
      const hw=x.measureText(wd.head).width, all=wide(); x.textAlign='left';
      const atSign=()=>{ const p=wd.head_th && [wd.head_th+'\u00a0↔', wd.th]; return p && p.every(l=>x.measureText(l).width<=room) ? p : null; };   // two meanings: one on each line
      let two=null, tf=28; for(; tf>=20 && !two; tf-=2){ x.font=`600 ${tf}px Sarabun, sans-serif`; two=lines(x, mean, room, 1, true) || atSign() || lines(x, mean, room, 2, !wd.head_th) || lines(x, mean, room, 2, true); if(two) break; }
      two=two || [mean]; const hy=by+ch/2-(two.length>1 ? 34 : 22);
      x.font=`600 ${hf}px Fredoka, sans-serif`; x.fillStyle='#2d2a5a'; x.fillText(wd.head, cx-all/2, hy); x.fillStyle='#8f84e8'; x.fillText(q, cx-all/2+hw, hy);
      x.textAlign='center'; x.fillStyle='#6b6480'; x.font=`600 ${tf}px Sarabun, sans-serif`;
      two.forEach((l,j)=>x.fillText(l, cx, hy+44+j*tf*1.25));
      boxes.push([bx,by,bx+cw,by+ch].map((v,j)=>Math.round(v/(j%2?H:W)*1000)));
      return;
    }
    if(wd.clue){   // group words: "a ? of cows" and, under it, the meaning on one or two lines
      let hf=44; const [p,q]=wd.clue.split('?'), size=()=>{ x.font=`600 ${hf}px Fredoka, sans-serif`; return [p,'?',q].map(s=>x.measureText(s).width); };
      while(size().reduce((a,b)=>a+b)>room && hf>24) hf-=2;
      let two=null, tf=28; for(; tf>=20; tf-=2){ x.font=`600 ${tf}px Sarabun, sans-serif`; two=lines(x, wd.th, room, 1, true) || lines(x, wd.th, room, 2, false) || lines(x, wd.th, room, 2, true); if(two) break; }
      two=two || [wd.th]; const hy=by+ch/2-(two.length>1 ? 34 : 22), ws=size(); let at=cx-ws.reduce((a,b)=>a+b)/2; x.textAlign='left';
      [p,'?',q].forEach((s,j)=>{ x.fillStyle=j===1 ? '#8f84e8' : '#2d2a5a'; x.fillText(s, at, hy); at+=ws[j]; });
      x.textAlign='center'; x.fillStyle='#6b6480'; x.font=`600 ${tf}px Sarabun, sans-serif`;
      two.forEach((l,j)=>x.fillText(l, cx, hy+44+j*tf*1.25));
      boxes.push([bx,by,bx+cw,by+ch].map((v,j)=>Math.round(v/(j%2?H:W)*1000)));
      return;
    }
    // the biggest size that fits (fewest lines at that size; ★ cards two at most, for the badge); a break inside brackets only when it gives bigger letters
    const fit=soft=>{ for(let f=36; f>=22; f-=2){ x.font=`600 ${f}px Sarabun, sans-serif`; for(const n of (wd.star ? [1,2] : [1,2,3])){ const l=lines(x, wd.th, room, n, soft); if(l) return { f, l }; } } return null; };
    const hard=fit(false), any=fit(true), pick=hard && (!any || hard.f>=any.f-4) ? hard : any;
    if(pick){ fs=pick.f; ls=pick.l; }
    if(!ls){ fs=20; ls=[wd.th]; }
    x.font=`600 ${fs}px Sarabun, sans-serif`;
    x.fillStyle='#2d2a5a';
    const y0=by+ch/2+(wd.star?8:3)-(ls.length-1)*fs*0.62;
    ls.forEach((l,j)=>x.fillText(l,cx,y0+j*fs*1.24));
    boxes.push([bx,by,bx+cw,by+ch].map((v,j)=>Math.round(v/(j%2?H:W)*1000)));
  });
  return { img:c.toDataURL('image/jpeg',0.9), w:W, h:H, boxes };
}
</script>"""
PAGE = re.sub(r'F:([a-z0-9-]+\.woff2)', lambda m: font(m.group(1)), PAGE)

slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

async def main(src, out, only=()):
    d = json.loads(Path(src).read_text('utf8')); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        pg = await b.new_page(); await pg.set_content(PAGE); await pg.wait_for_timeout(300)
        for g in d['groups']:
            if only and not any(slug(g['title']).endswith('-' + slug(o)) for o in only): continue
            r = await pg.evaluate('([g,s,p])=>draw(g,s,p)', [g, g.get('subtitle', d.get('subtitle', '')), g.get('plus', d.get('plus', True))])   # a group can drop the "+ …" too
            name = slug(g['title'])
            (out / f'{name}.jpg').write_bytes(base64.b64decode(r['img'].split(',', 1)[1]))
            meta = { 'crop': False, **({'replace': True} if g.get('replace') else {}), 'title': g['title'], 'title_th': g.get('title_th', ''), 'category': d['category'], 'level': d.get('level', 'intermediate'),
                     'stage': g.get('stage', d.get('stage')), 'cefr': g.get('cefr', d.get('cefr')),
                     'items': [{ 'word': w['word'], 'th': f"{w['head']} {w.get('sign', '=')} {w['th']}" if w.get('head') else w['th'], **({'alts': w['alts']} if w.get('alts') else {}), 'box': bx } for w, bx in zip(g['words'], r['boxes'])],
                     'sentences': [{ 'en': w['en'], 'th': w['en_th'], 'words': [w['word']] } for w in g['words'] if w.get('en')] }
            (out / f'{name}.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), 'utf8')
            print(f'{name}: {len(g["words"])} words, {r["w"]}x{r["h"]}')
        await b.close()

asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
