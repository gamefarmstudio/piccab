// Piccab — 🔔 a daily reminder on this device (web push; the server side is src/push.js).
// The learner picks a time. The app works out how many words will be due on each of the coming days — of what is being
// practised (🎯) — and sends just those numbers with the groups' names; the server sends one push a day at that time.
// pv-remind { uid, on (the account), here (this device), at (minutes after midnight), ep (this device's address), chk, sent }
import { $, el, S, store, tally, UI } from './core.js';
import { dayNo, srsOf } from './progress.js';
import { closeModal, openModal } from './scene.js';
import { days, renderHome } from './home.js';
import { openLogin, user } from './account.js';
import { FOCUS_MINE, focusIds, groupName, scopeWords } from './focus.js';
import { installApp, isIOS, isStandalone } from './pwa.js';
import { accessToken } from './sync.js';

var REM={ t:null, key:null };
const remindTime=at=>String(Math.floor(at/60)).padStart(2,'0')+':'+String(at%60).padStart(2,'0');
function remindInfo(){ const v=store.get('pv-remind',null); return v && user && v.uid===user.id ? v : null; }
function remindSave(o){ if(user) store.set('pv-remind',{ ...(remindInfo()||{ uid:user.id, on:false, here:false, at:1140 }), ...o }); }
async function pushApi(method, path, body, keepalive){
  const tok=await accessToken(); if(!tok) return { ok:false, status:401, j:{} };
  const r=await fetch('/api/push'+path,{ method, keepalive:!!keepalive, headers:{ 'content-type':'application/json', authorization:'Bearer '+tok }, body:body ? JSON.stringify(body) : undefined }).catch(()=>null);
  return { ok:!!(r && r.ok), status:r ? r.status : 0, j:r ? await r.json().catch(()=>({})) : {} };
}
// can this browser show it? 'ok' | 'ios' (iPhone/iPad: only once installed) | 'inapp' (LINE, Facebook…) | 'none' | 'denied'
function remindCan(){
  if(/\bLine\/|FBAN|FBAV|Instagram/i.test(navigator.userAgent)) return 'inapp';
  if(isIOS() && !isStandalone()) return 'ios';
  if(!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) return 'none';
  return Notification.permission==='denied' ? 'denied' : 'ok';
}
// what there will be to say on the coming days (see src/push.js)
function remindPlan(){
  const t=dayNo(), n=Array(15).fill(0);
  for(const w of scopeWords('focus')){ if(w.st==='todo') continue; const r=srsOf(w.sc.id,w.pid); if(!r) continue; for(let k=Math.max(0,r.d-t); k<15; k++) n[k]++; }
  let last=0; for(const k in days) if(days[k] && days[k].n>0){ const [y,m,d]=k.split('-').map(Number), x=Math.round(Date.UTC(y,m-1,d)/86400000); if(x>last) last=x; }
  return { d0:t, n, last, names:focusIds().slice(0,3).map(id=>id===FOCUS_MINE ? (UI==='en' ? 'My scenes' : 'ฉากของฉัน') : groupName(id)) };
}
// after practising, or a new choice of what to practise: send the new numbers a little later (at once when the app is left)
function remindSoon(){ if(!(remindInfo()||{}).on) return; clearTimeout(REM.t); REM.t=setTimeout(()=>remindSend(), 15000); }
async function remindSend(keepalive){
  clearTimeout(REM.t); REM.t=null;
  const i=remindInfo(); if(!i || !i.on || navigator.onLine===false) return;
  const plan=remindPlan(), sig=JSON.stringify([plan,UI]); if(i.sent===sig) return;
  const r=await pushApi('POST','/plan',{ plan, lang:UI==='en'?'en':'th' }, keepalive);
  if(r.ok) remindSave({ sent:sig });
}
document.addEventListener('visibilitychange',()=>{ if(document.hidden && REM.t) remindSend(true); });

const keyBytes=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')), c=>c.charCodeAt(0));
async function remindSub(key, make){       // this device's subscription (make: a new one if there is none for this key)
  const reg=await navigator.serviceWorker.getRegistration('/'); if(!reg) return null;
  let s=await reg.pushManager.getSubscription();
  if(s && key && s.options && s.options.applicationServerKey){
    const a=new Uint8Array(s.options.applicationServerKey), b=keyBytes(key); if(a.length!==b.length || a.some((x,i)=>x!==b[i])){ await s.unsubscribe(); s=null; } }
  if(!s && make){ await navigator.serviceWorker.ready; s=await reg.pushManager.subscribe({ userVisibleOnly:true, applicationServerKey:keyBytes(key) }); }
  return s;
}
async function remindOn(at){
  const s=await remindSub(REM.key, true); if(!s) throw new Error('no_sw');
  const r=await pushApi('POST','',{ sub:s.toJSON(), at, tz:Intl.DateTimeFormat().resolvedOptions().timeZone||'Asia/Bangkok', lang:UI==='en'?'en':'th', plan:remindPlan() });
  if(r.ok) remindSave({ on:true, here:true, at, ep:s.endpoint, chk:Date.now(), sent:JSON.stringify([remindPlan(),UI]) });
  return r;
}
async function remindOff(){
  const i=remindInfo(); let s=null; try{ s=await remindSub(null,false); }catch(e){}
  const ep=s ? s.endpoint : i && i.ep; if(!ep){ remindSave({ here:false }); return { ok:true, j:{} }; }
  const r=await pushApi('POST','/off',{ endpoint:ep });
  if(r.ok){ remindSave({ here:false, on:!!r.j.on, ep:null, sent:null }); if(s) await s.unsubscribe().catch(()=>{}); }
  return r;
}
// signing out: the reminders of this account stop on this device
async function remindSignOut(){ const i=remindInfo(); if(i && i.here) await Promise.race([remindOff().catch(()=>{}), new Promise(r=>setTimeout(r,4000))]); }
// signed in: is it on for the account (set on another device)? Is this device's address still the same?
async function remindStart(){
  if(!user || navigator.onLine===false) return;
  const i=remindInfo();
  if(!i || Date.now()-(i.chk||0) > 6*3600e3){
    const r=await pushApi('GET',''); if(!r.ok) return;
    REM.key=r.j.key; remindSave({ on:r.j.on, at:r.j.at, chk:Date.now() });
    if(i && i.here && remindCan()==='ok' && Notification.permission==='granted'){
      try{ const s=await remindSub(REM.key, true); if(s && (s.endpoint!==i.ep || !r.j.on)) await remindOn(r.j.at); }catch(e){ console.warn('reminder', e); }
    }
    if(S.view==='home') renderHome();
  }
  remindSend();
}
// ---------- the dialog ----------
const REM_ERR={ needs_update:'ระบบเตือนยังไม่พร้อม ผู้ดูแลต้องรัน SQL ของระบบเตือนก่อน', rate_limited:'เพิ่งส่งไปเมื่อกี้ รอสักครู่แล้วลองใหม่', not_sent:'ส่งไม่สำเร็จ ลองปิดแล้วเปิดการเตือนใหม่', unauthorized:'กรุณาเข้าสู่ระบบใหม่อีกครั้ง' };
const remindErr=r=>REM_ERR[r && r.j && r.j.error] || 'เชื่อมต่อไม่สำเร็จ ลองใหม่อีกครั้ง';
function remindLabel(){ const i=remindInfo(); return i && i.here && i.on ? `🔔 เตือนทุกวัน ${remindTime(i.at)} น.` : '🔔 ตั้งเวลาเตือน'; }
function remindButton(cls){ return el('button',{type:'button',class:cls||'linkbtn',onclick:openRemind,text:remindLabel()}); }
async function openRemind(){
  if(!user){
    openModal(m=>m.append(el('h3',{text:'🔔 เตือนให้ฝึกทุกวัน'}), el('p',{text:'เข้าสู่ระบบก่อน เพื่อให้เตือนตามคำที่ถึงรอบของคุณ'}),
      el('div',{class:'row'}, el('span',{class:'sp'}), el('button',{text:'ไว้ทีหลัง',onclick:closeModal}), el('button',{class:'primary',text:'เข้าสู่ระบบ',onclick:()=>{ closeModal(); openLogin(); }}))));
    return;
  }
  const can=remindCan();
  if(can!=='ok'){
    openModal(m=>m.append(el('h3',{text:'🔔 เตือนให้ฝึกทุกวัน'}),
      el('p',{text: can==='ios' ? 'บน iPhone / iPad ต้องติดตั้ง Piccab ไว้ที่หน้าจอโฮมก่อน แล้วเปิดจากไอคอนนั้นเพื่อตั้งเวลาเตือน'
        : can==='inapp' ? 'เบราว์เซอร์ในแอปนี้แสดงการแจ้งเตือนไม่ได้ เปิด piccab.com ใน Chrome หรือ Safari แทน'
        : can==='denied' ? 'การแจ้งเตือนของ Piccab ถูกปิดไว้ในเบราว์เซอร์ แตะไอคอนหน้าที่อยู่เว็บ → สิทธิ์ (หรือการตั้งค่าเว็บไซต์) → การแจ้งเตือน → อนุญาต แล้วลองใหม่'
        : 'เบราว์เซอร์นี้แสดงการแจ้งเตือนไม่ได้ ลองใช้ Chrome, Edge, Firefox หรือ Safari รุ่นใหม่' }),
      el('div',{class:'row'}, el('span',{class:'sp'}), el('button',{text:'ปิด',onclick:closeModal}), can==='ios' ? el('button',{class:'primary',text:'วิธีติดตั้ง',onclick:()=>{ closeModal(); installApp(); }}) : null)));
    return;
  }
  openModal(m=>{
    const box=el('div',{class:'rembox'}); m.append(el('h3',{text:'🔔 เตือนให้ฝึกทุกวัน'}), box); box.append(el('p',{class:'note',text:'กำลังโหลด…'}));
    const sel=el('select',{id:'remAt','aria-label':'เวลาเตือน'}); for(let t=360; t<=1290; t+=30) sel.append(el('option',{value:String(t),text:remindTime(t)}));
    const say=el('p',{class:'note remmsg',role:'status'});
    const draw=()=>{
      const i=remindInfo()||{ at:1140 }, on=!!(i.here && i.on), ids=focusIds();
      sel.value=String(i.at); if(!sel.value) sel.value='1140';
      const names=el('span',{'data-noi18n':'',text:remindPlan().names.join(', ')});
      const go=el('button',{class:'primary',text:on ? 'บันทึกเวลา' : 'เปิดการเตือน'});
      go.addEventListener('click',async()=>{
        go.disabled=true; say.textContent='';
        try{
          if(await Notification.requestPermission()!=='granted'){ say.textContent='ยังไม่ได้อนุญาตการแจ้งเตือน กดอีกครั้งแล้วเลือก “อนุญาต”'; go.disabled=false; return; }
          const r=await remindOn(+sel.value);
          if(!r.ok){ say.textContent=remindErr(r); go.disabled=false; return; }
          tally('push_on'); draw(); say.textContent=`✓ จะเตือนทุกวันเวลา ${remindTime(+sel.value)} น.`; if(S.view==='home') renderHome();
        }catch(e){ console.warn('reminder', e); say.textContent='เปิดไม่สำเร็จบนเครื่องนี้ ลองใหม่อีกครั้ง'; go.disabled=false; }
      });
      const test=on && el('button',{class:'remtest',text:'ลองส่งตอนนี้',onclick:async()=>{ test.disabled=true; say.textContent='กำลังส่ง…'; const r=await pushApi('POST','/test',{}); say.textContent=r.ok ? '✓ ส่งแล้ว ดูที่แถบแจ้งเตือน' : remindErr(r); test.disabled=false; }});
      const off=on && el('button',{class:'linkbtn remoff',text:'ปิดการเตือนบนเครื่องนี้',onclick:async()=>{ off.disabled=true; const r=await remindOff(); if(!r.ok){ say.textContent=remindErr(r); off.disabled=false; return; } tally('push_off'); draw(); say.textContent='ปิดการเตือนบนเครื่องนี้แล้ว'; if(S.view==='home') renderHome(); }});
      box.replaceChildren(
        el('label',{class:'remrow'}, el('span',{text:'เตือนทุกวันเวลา'}), sel),
        ids.length ? el('p',{class:'note'}, el('span',{text:'🎯 นับเฉพาะที่กำลังฝึก: '}), names) : el('p',{class:'note',text:'นับคำที่ถึงรอบจากทุกกลุ่ม · เลือกเฉพาะกลุ่มได้ที่ 🎯 หน้าแรก'}),
        el('p',{class:'note',text:'วันละครั้ง ถ้าวันนั้นฝึกแล้วและไม่มีคำถึงรอบจะไม่เตือน · ไม่เปิดแอปเกิน 2 สัปดาห์จะหยุดเตือนเอง'}),
        say, el('div',{class:'row'}, test||null, el('span',{class:'sp'}), el('button',{text:'ปิด',onclick:closeModal}), go), off||null);
    };
    pushApi('GET','').then(r=>{
      if(!r.ok){ box.replaceChildren(el('p',{class:'note',text:remindErr(r)}), el('div',{class:'row'}, el('span',{class:'sp'}), el('button',{text:'ปิด',onclick:closeModal}))); return; }
      REM.key=r.j.key; remindSave({ on:r.j.on, at:r.j.at, chk:Date.now() }); draw();
    });
  });
}
$('#remindLink').addEventListener('click',openRemind);
// opened from a reminder
{ const u=new URL(location.href); if(u.searchParams.get('from')==='push'){ tally('push_open'); u.searchParams.delete('from'); try{ history.replaceState(null,'',u.pathname+u.search+u.hash); }catch(e){} } }

export { openRemind, remindButton, remindLabel, remindSignOut, remindSoon, remindStart };
