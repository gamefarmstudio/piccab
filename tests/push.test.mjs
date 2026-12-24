// 🔔 Daily reminders: the message is encrypted for the device (RFC 8291's own example, then read back as a browser would),
// signed (VAPID), sent only to push services, only when there is something to say; devices that are gone are removed.
import assert from 'node:assert/strict';
import worker from '../src/worker.js';
import { cleanPlan, cleanSub, encryptPush, localDay, pushMessage } from '../src/push.js';
const u = s => new Uint8Array(Buffer.from(s, 'base64url')), b = x => Buffer.from(x).toString('base64url'), S = crypto.subtle, EC = { name: 'ECDH', namedCurve: 'P-256' };

{ // RFC 8291, appendix A
  const P = u('BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8'), jwk = { kty: 'EC', crv: 'P-256', x: b(P.subarray(1, 33)), y: b(P.subarray(33)) };
  const keys = { publicKey: await S.importKey('jwk', jwk, EC, true, []), privateKey: await S.importKey('jwk', { ...jwk, d: 'yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw' }, EC, true, ['deriveBits']) };
  const out = await encryptPush({ p256dh: 'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4', auth: 'BTBZMqHH6r4Tts7J_aSIgg' }, 'When I grow up, I want to be a watermelon', { keys, salt: u('DGv6ra1nlYgDCS1FRnbzlw') });
  assert.equal(b(out), 'DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN');
}
// a device: its keys, and reading what it was sent
async function device(endpoint) {
  const k = await S.generateKey(EC, true, ['deriveBits']), pub = new Uint8Array(await S.exportKey('raw', k.publicKey)), auth = crypto.getRandomValues(new Uint8Array(16));
  const hk = async (salt, ikm, info, n) => new Uint8Array(await S.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, await S.importKey('raw', ikm, 'HKDF', false, ['deriveBits']), n * 8));
  return { sub: { endpoint, keys: { p256dh: b(pub), auth: b(auth) } }, read: async body => {
    const salt = body.slice(0, 16), as = body.slice(21, 86), ct = body.slice(86), sh = new Uint8Array(await S.deriveBits({ name: 'ECDH', public: await S.importKey('raw', as, EC, false, []) }, k.privateKey, 256));
    const ikm = await hk(auth, sh, new Uint8Array([...Buffer.from('WebPush: info\0'), ...pub, ...as]), 32), T = x => new Uint8Array(Buffer.from(x));
    const key = await S.importKey('raw', await hk(salt, ikm, T('Content-Encoding: aes128gcm\0'), 16), 'AES-GCM', false, ['decrypt']);
    const pt = new Uint8Array(await S.decrypt({ name: 'AES-GCM', iv: await hk(salt, ikm, T('Content-Encoding: nonce\0'), 12) }, key, ct));
    assert.equal(pt.at(-1), 2); return JSON.parse(Buffer.from(pt.slice(0, -1)).toString()); } };
}
// what it says
const NOW = Date.parse('2026-12-24T12:00:00Z'), T = localDay('Asia/Bangkok', NOW), row = (plan, o = {}) => ({ tz: 'Asia/Bangkok', lang: 'th', plan, ...o });
assert.equal(localDay('Asia/Bangkok', Date.parse('2026-12-24T17:30:00Z')), T + 1);      // half past midnight in Bangkok
assert.equal(pushMessage(row({ d0: T - 1, n: [2, 5, 9], last: T - 1, names: ['สำนวน (Idioms)'] }), NOW).body, 'วันนี้มีคำถึงรอบ 5 คำ · สำนวน (Idioms)');
assert.equal(pushMessage(row({ d0: T, n: [1], last: T, names: [] }, { lang: 'en' }), NOW).body, '1 word due today');
assert.equal(pushMessage(row({ d0: T, n: [0], last: T }), NOW), null);                   // practised today, nothing due
assert.match(pushMessage(row({ d0: T - 2, n: [0, 0, 0], last: T - 2 }), NOW).title, /ฝึกคำศัพท์/);
assert.equal(pushMessage(row({ d0: T - 15, n: [3], last: 0 }), NOW), null);              // not opened for two weeks: quiet
assert.equal(pushMessage(row({}), NOW), null);
assert.ok(pushMessage(row({}), NOW, true));                                              // "send one now" always says something
assert.deepEqual(cleanPlan({ d0: '5', n: [1, -2, 'x', 1e9], names: ['a\nb', '', 'c'.repeat(99), 'd', 'e'], last: null }), { d0: 5, last: 0, n: [1, 0, 0, 99999], names: ['ab', 'c'.repeat(60)] });
// only push services
const A = await device('https://fcm.googleapis.com/fcm/send/a'), B = await device('https://web.push.apple.com/b');
assert.ok(cleanSub(A.sub) && cleanSub(B.sub));
for (const e of ['http://fcm.googleapis.com/x', 'https://fcm.googleapis.com.evil.com/x', 'https://evil.com/fcm.googleapis.com', 'https://fcm.googleapis.com:8443/x', 'https://127.0.0.1/x', 'x']) assert.equal(cleanSub({ ...A.sub, endpoint: e }), null, e);
assert.equal(cleanSub({ endpoint: A.sub.endpoint, keys: { p256dh: 'AAAA', auth: A.sub.keys.auth } }), null);

// the routes and the scheduled run, with a small stand-in for the database
const UID = '11111111-2222-4333-8444-555555555555', db = { push_keys: [], push_subs: [], push_prefs: [] }; let sent = [], due = [], gone = false, noTable = false;
const J = (x, s = 200) => new Response(s === 204 ? null : JSON.stringify(x), { status: s });
globalThis.fetch = async (url, init = {}) => {
  const U = new URL(url), h = new Headers(init.headers);
  if (!U.hostname.endsWith('supabase.co')) { sent.push({ url, h, body: new Uint8Array(init.body) }); return new Response(null, { status: gone && url.endsWith('/b') ? 410 : 201 }); }
  if (U.pathname === '/auth/v1/user') return h.get('authorization') === 'Bearer push-user' ? J({ id: UID, email: 'a@b.c' }) : J({}, 401);
  if (noTable) return J({ code: 'PGRST205' }, 404);
  assert.equal(h.get('apikey'), 'sb_secret_x');
  if (U.pathname.endsWith('/rpc/push_take')) return J(due);
  const t = U.pathname.split('/').pop(), key = { push_keys: 'id', push_subs: 'endpoint', push_prefs: 'user_id' }[t], q = U.searchParams;
  const hit = r => ['id', 'user_id', 'endpoint'].every(k => { const f = q.get(k); return !f || (f.startsWith('eq.') ? String(r[k]) === f.slice(3) : f.startsWith('in.(') && f.includes('"' + r[k] + '"')); });
  const m = init.method || 'GET', body = init.body && JSON.parse(init.body);
  if (m === 'POST') { const old = db[t].find(r => r[key] === body[key]); if (!old) db[t].push(body); else if (/merge/.test(h.get('prefer'))) Object.assign(old, body); return J(null, 201); }
  if (m === 'PATCH') { db[t].filter(hit).forEach(r => Object.assign(r, body)); return J(null, 204); }
  if (m === 'DELETE') { db[t] = db[t].filter(r => !hit(r)); return J(null, 204); }
  return J(db[t].filter(hit).sort((x, y) => String(y.created_at).localeCompare(String(x.created_at))));
};
const env = { ASSETS: {}, SUPABASE_SECRET_KEY: 'sb_secret_x' };
const call = (path, body, tok = 'push-user') => worker.fetch(new Request('https://piccab.com/api/push' + path, { method: body ? 'POST' : 'GET', headers: { authorization: 'Bearer ' + tok, 'content-type': 'application/json' }, body: body && JSON.stringify(body) }), env, { waitUntil() {} });
assert.equal((await call('', null, 'bad')).status, 401);
noTable = true; assert.deepEqual([(await call('')).status, (await (await call('')).json()).error], [503, 'needs_update']); noTable = false;
const g0 = await (await call('')).json(); assert.equal(u(g0.key).length, 65); assert.deepEqual([g0.on, g0.at, g0.devices, db.push_keys.length], [false, 1140, 0, 1]);
assert.ok(!JSON.stringify(g0).includes(JSON.parse(db.push_keys[0].priv).d));             // the private key stays on the server
assert.equal((await (await call('')).json()).key, g0.key);
const today = localDay('Asia/Bangkok'), plan = { d0: today, n: [4, 6], last: 0, names: ['สำนวน (Idioms)'] };
assert.equal((await call('', { sub: { ...A.sub, endpoint: 'https://evil.com/x' }, at: 1140, tz: 'Asia/Bangkok', plan })).status, 400);
assert.equal((await call('', { sub: A.sub, at: 1500, plan })).status, 400);
for (const d of [A, B]) assert.equal((await call('', { sub: d.sub, at: 1140, tz: 'Asia/Bangkok', lang: 'th', plan })).status, 200);
assert.deepEqual([db.push_subs.length, db.push_prefs[0].at_min, db.push_prefs[0].tz, db.push_prefs[0].user_id], [2, 1140, 'Asia/Bangkok', UID]);
assert.equal((await call('', { sub: A.sub, at: 480, tz: 'Mars/Base', plan })).status, 200); assert.deepEqual([db.push_prefs[0].tz, db.push_prefs[0].at_min, db.push_subs.length], ['Asia/Bangkok', 480, 2]);
// send one now: readable by the device, signed by the key the browser was given
assert.deepEqual(await (await call('/test', {})).json(), { sent: 2 });
const mA = sent.find(x => x.url === A.sub.endpoint), got = await A.read(mA.body);
assert.deepEqual([got.title, got.body, got.url], ['🔁 ถึงเวลาทบทวนคำศัพท์', 'วันนี้มีคำถึงรอบ 4 คำ · สำนวน (Idioms)', '/app?from=push']);
const [, jwt, k] = /^vapid t=([^,]+), k=(.+)$/.exec(mA.h.get('authorization')), [h1, c1, s1] = jwt.split('.'), claims = JSON.parse(Buffer.from(c1, 'base64url'));
assert.equal(k, g0.key); assert.equal(claims.aud, 'https://fcm.googleapis.com'); assert.ok(claims.exp > Date.now() / 1000 && claims.exp < Date.now() / 1000 + 86400);
assert.ok(await S.verify({ name: 'ECDSA', hash: 'SHA-256' }, await S.importKey('raw', u(k), { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']), u(s1), Buffer.from(h1 + '.' + c1)));
assert.equal((await call('/test', {})).status, 429);
// the scheduled run: sends what is due, skips what is hours late or has nothing to say, drops devices that are gone
const cron = async c => { const w = []; await worker.scheduled({ cron: c }, env, { waitUntil: p => w.push(p) }); await Promise.all(w); return w.length; };
const subs = [A, B].map(d => ({ endpoint: d.sub.endpoint, ...d.sub.keys }));
sent = []; gone = true; due = [{ user_id: UID, lang: 'en', tz: 'Asia/Bangkok', plan, late_min: 3, subs }, { user_id: 'x', lang: 'th', tz: 'Asia/Bangkok', plan, late_min: 400, subs }, { user_id: 'y', lang: 'th', tz: 'Asia/Bangkok', plan: { d0: today, n: [0], last: today }, late_min: 1, subs }];
assert.equal(await cron('*/10 * * * *'), 1); assert.equal(sent.length, 2); assert.equal((await A.read(sent.find(x => x.url === A.sub.endpoint).body)).body, '4 words due today · สำนวน (Idioms)');
assert.deepEqual(db.push_subs.map(x => x.endpoint), [A.sub.endpoint]);
sent = []; noTable = true; await cron('*/10 * * * *'); assert.equal(sent.length, 0); noTable = false;
// new numbers after practising; off on this device
assert.equal((await call('/plan', { plan: { ...plan, n: [0, 1] }, lang: 'en' })).status, 200); assert.deepEqual([db.push_prefs[0].plan.n, db.push_prefs[0].lang], [[0, 1], 'en']);
assert.deepEqual(await (await call('/off', { endpoint: A.sub.endpoint })).json(), { on: false, devices: 0 }); assert.equal(db.push_prefs[0].enabled, false);
assert.equal((await call('/off', {})).status, 400);
console.log('reminders (web push) ok');
