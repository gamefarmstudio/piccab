// Piccab — 🎤 how much of a sentence was said: compares what the browser heard with the sentence, word by word in order.
// Forgiving where speech recognition is not reliable: spelling (metre / meter), numbers (100 / a hundred), words that
// sound the same (to / two), a word written as one or two, one letter off in a long word, a lost -s, and small words (a, the, in …)
// it dropped or swapped — those count when a word after them was heard. The other words must be there, in order.

const HEAR_SMALL=new Set('a an the to in on at of is are was were am be and or for with by from as it its his her their our my your this that some do does did has have had will would not'.split(' '));
const HEAR_SAME=[ 'to too two 2', 'for four 4', 'one won 1', 'eight ate 8', 'their there', 'hear here', 'know no', 'sea see', 'by buy bye', 'new knew', 'right write', 'sun son', 'meet meat', 'where wear', 'weather whether',
  'our hour', 'wait weight', 'week weak', 'piece peace', 'hole whole', 'road rode', 'blue blew', 'flour flower', 'tail tale', 'plane plain', 'break brake', 'wood would', 'be bee', 'red read', 'threw through', 'past passed',
  'gray grey', 'mom mum', 'practice practise', 'check cheque', 'program programme', 'tire tyre', 'pajamas pyjamas', 'jewelry jewellery', 'plow plough', 'ok okay', 'mister mr', 'missus mrs', 'doctor dr',
  'zero 0', 'three 3', 'five 5', 'six 6', 'seven 7', 'nine 9', 'ten 10', 'eleven 11', 'twelve 12', 'thirteen 13', 'fourteen 14', 'fifteen 15', 'sixteen 16', 'seventeen 17', 'eighteen 18', 'nineteen 19',
  'twenty 20', 'thirty 30', 'forty 40', 'fifty 50', 'sixty 60', 'seventy 70', 'eighty 80', 'ninety 90', 'hundred 100', 'thousand 1000' ];
const HEAR_AS={}; for(const g of HEAR_SAME){ const w=g.split(' '); for(const x of w) HEAR_AS[x]=w[0]; }
const HEAR_SHORT={ "can't":'can not', cannot:'can not', "won't":'will not', "shan't":'shall not', "let's":'let us' };
// a piece of text → the words as compared
function hearTokens(text){
  const s=String(text||'').toLowerCase().replace(/[’‘`]/g,"'").replace(/\b([a-z])\.([a-z])\.?(?![a-z])/g,'$1$2')   // a.m. → am
    .replace(/(\d),(?=\d{3})/g,'$1').replace(/\b(\d{1,2}):00\b/g,"$1 o'clock").replace(/\$(\d+)/g,'$1 dollars').replace(/%/g,' percent ')
    .replace(/\b(\d+) ?(km|cm|kg|m)\b/g,(_,n,u)=>n+' '+({ km:'kilometer', cm:'centimeter', kg:'kilogram', m:'meter' })[u])
    .replace(/[^a-z0-9' ]+/g,' ');
  const out=[];
  for(let w of s.split(/\s+/)){
    w=w.replace(/^'+|'+$/g,''); if(!w) continue;
    w=HEAR_SHORT[w] || w.replace(/n't$/,' not').replace(/'m$/,' am').replace(/'re$/,' are').replace(/'ve$/,' have').replace(/'ll$/,' will').replace(/'d$/,' would').replace(/^(it|he|she|that|what|there|where|who|here)'s$/,'$1 is').replace(/'/g,'');
    for(let x of w.split(' ')){
      const n=/^\d\d$/.test(x) && +x>20 && +x%10 ? [String(+x-+x%10), String(+x%10)] : /^[1-9]00$/.test(x) && x!=='100' ? [x[0],'100'] : [x];
      for(let y of n){
        y=y.replace(/^(.*(?:met|cent|theat|lit|fib))re(s?)$/,'$1er$2').replace(/^(.*(?:col|fav|neighb|harb|hon|hum|lab|flav|behavi|rum))our/,'$1or').replace(/([a-z]{3})is(e|es|ed|ing)$/,'$1iz$2').replace(/ell(ed|ing|er|ers)$/,'el$1');
        out.push(HEAR_AS[y]||y);
      }
    }
  }
  return out;
}
// one letter different (left out, added or swapped), for words of five letters or more; the -s at the end of a shorter
// one too (want / wants): recognition drops it all the time, and the tile shows the right form
function hearNear(a, b){
  if(a===b) return true;
  if(Math.min(a.length,b.length)>2 && (a+'s'===b || b+'s'===a)) return true;
  if(Math.min(a.length,b.length)<5 || Math.abs(a.length-b.length)>1 || /\d/.test(a+b)) return false;
  let i=0; while(i<a.length && a[i]===b[i]) i++;
  const x=a.length>=b.length ? a.slice(i+1) : a.slice(i), y=b.length>=a.length ? b.slice(i+1) : b.slice(i);
  return x===y;
}
// words: the sentence's words in order; from: how many are in place; alts: what the browser may have heard.
// → how many words from the start are said now (never fewer than from)
function hearWords(words, from, alts){
  const T=[], tile=[]; words.forEach((w,k)=>hearTokens(w).forEach(t=>{ T.push(t); tile.push(k); }));
  const small=i=>HEAR_SMALL.has(T[i]) || T[i]==='to' || T[i]==='for' || (T[i]==='one' && /^(hundred|thousand)$/.test(T[i+1]||''));
  let best=from;
  const count=last=>{ let n=0; for(let i=0; i<T.length; i++){ if(i<=last) n=tile[i]+1; else { if(tile[i]<n) n=tile[i]; break; } } return n; };   // a word like "100-metre" counts when all of it was said
  for(const alt of alts||[]){
    const H=hearTokens(alt); if(!H.length) continue;
    for(let k=0; k<=from && k<words.length; k++){                                      // from the beginning, from where it stopped, or from a word in between
      const start=tile.indexOf(k); if(start<0) continue;
      const seen=new Set();
      const go=(i, j, skipped)=>{
        const key=i+','+j+','+skipped; if(i>=T.length || seen.has(key)) return; seen.add(key);
        for(let k=j; k<H.length && k<=j+3; k++){                                       // a few words more than the sentence has are fine ("um", said twice)
          if(hearNear(T[i],H[k]) || (H[k+1] && T[i].length>3 && T[i]===H[k]+H[k+1] && (k++,true))){ best=Math.max(best, count(i)); go(i+1, k+1, 0); }
          else if(T[i+1] && H[k].length>3 && T[i]+T[i+1]===H[k]){ best=Math.max(best, count(i+1)); go(i+2, k+1, 0); }
        }
        if(small(i) && skipped<2) go(i+1, j, skipped+1);
      };
      go(start, 0, 0);
    }
  }
  return best;
}

export { hearWords };
