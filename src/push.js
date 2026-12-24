// Piccab — 🔔 the daily reminder (web push), used by worker.js.
//   GET  /api/push        -> { key, on, at, devices }            (key: what the browser needs to subscribe)
//   POST /api/push        { sub, at, tz, lang, plan } -> on, at this time every day, on this device too
//   POST /api/push/plan   { plan, lang }  -> what there will be to review on the coming days (the app works it out)
//   POST /api/push/off    { endpoint } | { all:true } -> this device / every device
//   POST /api/push/test   -> one now, to the account's devices
// All need a sign-in. The scheduled run (every 10 minutes, wrangler.jsonc) sends to the accounts whose time has come.
// Tables: supabase/2026-12-reminders.sql. The signing keys are made here once and kept there (push_keys).
const enc = new TextEncoder();
const b64u = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = s => Uint8Array.from(atob(String(s).replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const cat = (...a) => { const o = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of a) { o.set(x, i); i += x.length; } return o; };
const EC = { name: 'ECDH', namedCurve: 'P-256' };

// ---------- the message, encrypted for one device (RFC 8291, aes128gcm) ----------
async function hkdf(salt, ikm, info, len) {
  const k = await crypto.subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, k, len * 8));
}
export async function encryptPush(sub, text, fixed) {      // fixed: { keys, salt }, to check it against the example in RFC 8291 (appendix A)
  const ua = unb64u(sub.p256dh), auth = unb64u(sub.auth);
  const keys = fixed ? fixed.keys : await crypto.subtle.generateKey(EC, true, ['deriveBits']);
  const salt = fixed ? fixed.salt : crypto.getRandomValues(new Uint8Array(16));
  const mine = new Uint8Array(await crypto.subtle.exportKey('raw', keys.publicKey));
  const theirs = await crypto.subtle.importKey('raw', ua, EC, false, []);
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: theirs }, keys.privateKey, 256));
  const ikm = await hkdf(auth, shared, cat(enc.encode('WebPush: info\0'), ua, mine), 32);
  const cek = await hkdf(salt, ikm, enc.encode('Content-Encoding: aes128gcm\0'), 16);
  const nonce = await hkdf(salt, ikm, enc.encode('Content-Encoding: nonce\0'), 12);
  const key = await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['encrypt']);
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv: nonce }, key, cat(enc.encode(text), new Uint8Array([2]))));
  return cat(salt, new Uint8Array([0, 0, 16, 0, mine.length]), mine, ct);
}
// ---------- the signature that says who sends it (VAPID, RFC 8292) ----------
export async function vapidAuth(endpoint, keys, now = Date.now()) {
  const part = o => b64u(enc.encode(JSON.stringify(o)));
  const head = part({ typ: 'JWT', alg: 'ES256' }) + '.' + part({ aud: new URL(endpoint).origin, exp: Math.floor(now / 1000) + 12 * 3600, sub: 'https://piccab.com' });
  const k = await crypto.subtle.importKey('jwk', { ...JSON.parse(keys.priv), key_ops: ['sign'], ext: true }, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  return `vapid t=${head}.${b64u(await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, k, enc.encode(head)))}, k=${keys.pub}`;
}
export async function newVapidKeys() {
  const p = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
  const { kty, crv, x, y, d } = await crypto.subtle.exportKey('jwk', p.privateKey);
  return { pub: b64u(await crypto.subtle.exportKey('raw', p.publicKey)), priv: JSON.stringify({ kty, crv, x, y, d }) };
}
let KEYS = null;
async function vapidKeys(env, q) {
  if (KEYS && KEYS.db === env.SUPABASE_URL) return KEYS;
  const read = async () => ((await q(env, 'push_keys?id=eq.1&select=pub,priv')) || [])[0];
  let k = await read();
  if (!k) {      // the first time; two at once: the first one written counts
    await q(env, 'push_keys?on_conflict=id', { method: 'POST', headers: { prefer: 'resolution=ignore-duplicates,return=minimal' }, body: JSON.stringify({ id: 1, ...(await newVapidKeys()) }) });
    k = await read();
  }
  return (KEYS = { ...k, db: env.SUPABASE_URL });
}
// Only the browsers' own push services: this Worker must not be sent to any other address.
const PUSH_HOSTS = /^(fcm\.googleapis\.com|jmt17\.google\.com|updates\.push\.services\.mozilla\.com|([\w-]+\.)*push\.apple\.com|([\w-]+\.)*notify\.windows\.com)$/;
export function cleanSub(s) {
  try {
    const u = new URL(s.endpoint);
    if (u.protocol !== 'https:' || u.port || !PUSH_HOSTS.test(u.hostname) || s.endpoint.length > 1000) return null;
    const p = String((s.keys || {}).p256dh || ''), a = String((s.keys || {}).auth || '');
    return unb64u(p).length === 65 && unb64u(a).length === 16 ? { endpoint: s.endpoint, p256dh: p, auth: a } : null;
  } catch (e) { return null; }
}
async function pushOne(sub, msg, keys) {      // 'ok' | 'gone' (the device took it back) | 'failed'
  try {
    const r = await fetch(sub.endpoint, { method: 'POST', body: await encryptPush(sub, JSON.stringify(msg)),
      headers: { authorization: await vapidAuth(sub.endpoint, keys), 'content-encoding': 'aes128gcm', 'content-type': 'application/octet-stream', ttl: '21600', urgency: 'normal' } });
    if (r.status === 404 || r.status === 410) return 'gone';
    if (!r.ok) console.log('push', r.status, new URL(sub.endpoint).hostname, (await r.text().catch(() => '')).slice(0, 160));
    return r.ok ? 'ok' : 'failed';
  } catch (e) { console.log('push', e && e.message); return 'failed'; }
}
// ---------- what it says ----------
// plan (made by the app): d0 = the day it was made (days since 1970, local), n[k] = words due on day d0+k if nothing is
// reviewed before, names = the groups being practised (🎯), last = the last day practised
export function cleanPlan(p) {
  p = p && typeof p === 'object' ? p : {};
  const int = (v, max) => { const n = Math.floor(Number(v)); return n > 0 ? Math.min(n, max) : 0; };
  return { d0: int(p.d0, 100000), last: int(p.last, 100000), n: (Array.isArray(p.n) ? p.n : []).slice(0, 15).map(x => int(x, 99999)),
    names: (Array.isArray(p.names) ? p.names : []).slice(0, 3).map(x => String(x).replace(/[\u0000-\u001f]/g, '').trim().slice(0, 60)).filter(Boolean) };
}
export function localDay(tz, now = Date.now()) {
  const [y, m, d] = new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit' }).format(now).split('-').map(Number);
  return Math.round(Date.UTC(y, m - 1, d) / 86400000);
}
// null: nothing to say (practised today with nothing due, or the app not opened for two weeks)
export function pushMessage(row, now = Date.now(), test = false) {
  const p = cleanPlan(row.plan), en = row.lang === 'en', today = localDay(row.tz || 'Asia/Bangkok', now), k = today - p.d0;
  if (!test && (!p.d0 || k > 14 || k < -1)) return null;
  const due = p.n[Math.max(0, Math.min(k, p.n.length - 1))] || 0, names = p.names.join(', ');
  const say = (title, body) => ({ title, body: [body, names].filter(Boolean).join(' · '), url: '/app?from=push' });
  if (due) return say(en ? '🔁 Time to review' : '🔁 ถึงเวลาทบทวนคำศัพท์', en ? `${due} word${due === 1 ? '' : 's'} due today` : `วันนี้มีคำถึงรอบ ${due} คำ`);
  if (test || p.last !== today) return say(en ? '📚 A few words today?' : '📚 ฝึกคำศัพท์กันวันนี้', en ? 'Pick up where you left off' : 'มาฝึกต่อจากที่ค้างไว้กัน');
  return null;
}
// ---------- the scheduled run ----------
const TAKE = 15, PER_USER = 3;      // 15 accounts × 3 devices a run: within Cloudflare's 50 requests per run on the free plan
export async function sendReminders(env, q, now = Date.now()) {
  if (!env.SUPABASE_SECRET_KEY) return { sent: 0, why: 'not_configured' };
  let rows;
  try { rows = await q(env, 'rpc/push_take', { method: 'POST', body: JSON.stringify({ p_n: TAKE }) }) || []; }
  catch (e) { return { sent: 0, why: 'needs_update' }; }                     // supabase/2026-12-reminders.sql not run yet
  if (!rows.length) return { sent: 0 };
  const keys = await vapidKeys(env, q), jobs = [];
  for (const r of rows) {
    if (r.late_min > 180) continue;      // missed by hours: tomorrow again, not in the middle of the night
    const msg = pushMessage(r, now); if (!msg) continue;
    for (const s of (r.subs || []).slice(0, PER_USER)) jobs.push([s, msg]);
  }
  const res = await Promise.all(jobs.map(([s, m]) => pushOne(s, m, keys)));
  await dropGone(env, q, jobs.map(j => j[0]), res);
  return { accounts: rows.length, sent: res.filter(x => x === 'ok').length, failed: res.filter(x => x === 'failed').length };
}
async function dropGone(env, q, subs, res) {
  const gone = subs.filter((s, i) => res[i] === 'gone').map(s => '"' + s.endpoint.replace(/["\\]/g, '') + '"');
  if (gone.length) await q(env, `push_subs?endpoint=in.(${encodeURIComponent(gone.join(','))})`, { method: 'DELETE' }).catch(() => {});
}
// ---------- /api/push ----------
export async function pushRoutes(request, env, url, { q, json, error, userInfo }) {
  if (!env.SUPABASE_SECRET_KEY) return error('not_configured', 503);
  const me = await userInfo(request, env); if (!me) return error('unauthorized', 401);
  const path = url.pathname.split('/')[3] || '', uid = me.uid, m = request.method;
  const body = m === 'POST' ? await request.json().catch(() => null) || {} : {}, lang = body.lang === 'en' ? 'en' : 'th';
  const up = { method: 'POST', headers: { prefer: 'resolution=merge-duplicates,return=minimal' } };
  const devices = () => q(env, `push_subs?user_id=eq.${uid}&select=endpoint,p256dh,auth&order=created_at.desc`).then(r => r || []);
  try {
    if (!path && m === 'GET') {
      const [k, prefs, subs] = await Promise.all([vapidKeys(env, q), q(env, `push_prefs?user_id=eq.${uid}&select=enabled,at_min`), devices()]);
      const p = (prefs || [])[0];
      return json({ key: k.pub, on: !!(p && p.enabled && subs.length), at: p ? p.at_min : 1140, devices: subs.length });
    }
    if (!path && m === 'POST') {
      const sub = cleanSub(body.sub), at = Math.floor(Number(body.at)); let tz = String(body.tz || '');
      if (!sub) return error('bad_subscription', 400);
      if (!(at >= 0 && at < 1440)) return error('bad_request', 400);
      try { localDay(tz); if (!/^[\w+\-/]{2,40}$/.test(tz)) throw 0; } catch (e) { tz = 'Asia/Bangkok'; }
      await q(env, 'push_subs?on_conflict=endpoint', { ...up, body: JSON.stringify({ ...sub, user_id: uid, created_at: new Date().toISOString() }) });   // a device used by another account before: now this one's
      for (const s of (await devices()).slice(PER_USER)) await q(env, `push_subs?endpoint=eq.${encodeURIComponent(s.endpoint)}`, { method: 'DELETE' });   // the newest three devices
      await q(env, 'push_prefs?on_conflict=user_id', { ...up, body: JSON.stringify({ user_id: uid, enabled: true, at_min: at, tz, lang, plan: cleanPlan(body.plan), updated_at: new Date().toISOString() }) });
      return json({ on: true, at });
    }
    if (path === 'plan' && m === 'POST') {
      await q(env, `push_prefs?user_id=eq.${uid}`, { method: 'PATCH', headers: { prefer: 'return=minimal' }, body: JSON.stringify({ plan: cleanPlan(body.plan), lang, updated_at: new Date().toISOString() }) });
      return json({ ok: true });
    }
    if (path === 'off' && m === 'POST') {
      const one = !body.all && typeof body.endpoint === 'string' ? `&endpoint=eq.${encodeURIComponent(body.endpoint)}` : body.all ? '' : null;
      if (one === null) return error('bad_request', 400);
      await q(env, `push_subs?user_id=eq.${uid}${one}`, { method: 'DELETE' });
      const left = (await devices()).length;
      if (!left) await q(env, `push_prefs?user_id=eq.${uid}`, { method: 'PATCH', headers: { prefer: 'return=minimal' }, body: JSON.stringify({ enabled: false }) });
      return json({ on: left > 0, devices: left });
    }
    if (path === 'test' && m === 'POST') {
      const p = ((await q(env, `push_prefs?user_id=eq.${uid}&select=lang,tz,plan,test_at`)) || [])[0], subs = await devices();
      if (!p || !subs.length) return error('no_device', 404);
      if (p.test_at && Date.now() - Date.parse(p.test_at) < 20000) return error('rate_limited', 429);
      await q(env, `push_prefs?user_id=eq.${uid}`, { method: 'PATCH', headers: { prefer: 'return=minimal' }, body: JSON.stringify({ test_at: new Date().toISOString() }) });
      const keys = await vapidKeys(env, q), msg = pushMessage(p, Date.now(), true), res = await Promise.all(subs.map(s => pushOne(s, msg, keys)));
      await dropGone(env, q, subs, res);
      return res.includes('ok') ? json({ sent: res.filter(x => x === 'ok').length }) : error('not_sent', 502);
    }
    return error('not_found', 404);
  } catch (e) {
    if (e.status === 404 || /PGRST20[25]|42P01/.test(String(e.body || ''))) return error('needs_update', 503);      // the SQL has not been run
    console.log('push api', e && e.message); return error('server_error', 502);
  }
}
