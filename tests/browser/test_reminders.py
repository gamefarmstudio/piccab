# 🔔 The daily reminder: pick a time → this device and the numbers for the coming days are saved; new numbers after
# practising or choosing what to practise; off again, and off when signing out. A push that arrives is shown by the
# service worker. Browsers that can't show one are told what to do. (Sending and encryption: tests/push.test.mjs.)
import asyncio, json, os, urllib.request
from playwright.async_api import async_playwright
from common import *
SITE = SERVER.replace('127.0.0.1', 'localhost')      # the service worker only starts on https or localhost
async def fwd(r):
    resp = await r.fetch(url=r.request.url.replace('https://oftzpfyydnmahkntucnj.supabase.co', FAKE)); await r.fulfill(response=resp)

def fake(path): return json.load(urllib.request.urlopen(urllib.request.Request(FAKE + path, headers={'apikey': 'sb_secret_test'})))
# headless Chrome has no push service to subscribe with: a stand-in with real keys. Playwright's own Chromium (headless
# shell, as on CI) always says notifications are blocked: the page is told they are allowed, and only a browser that
# really allows them shows the push.
STUB = """(()=>{ const b=x=>btoa(String.fromCharCode(...new Uint8Array(x))).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,''); let cur=null;
  window.__real=Notification.permission; window.__perm='granted'; Object.defineProperty(Notification,'permission',{ get:()=>window.__perm });
  Notification.requestPermission=async()=>window.__deny ? 'default' : 'granted';
  PushManager.prototype.getSubscription=async()=>cur;
  PushManager.prototype.subscribe=async o=>{ const k=await crypto.subtle.generateKey({name:'ECDH',namedCurve:'P-256'},true,['deriveBits']), p=b(await crypto.subtle.exportKey('raw',k.publicKey)), a=b(crypto.getRandomValues(new Uint8Array(16)));
    window.__opts=[o.userVisibleOnly, o.applicationServerKey.length]; const ep='https://fcm.googleapis.com/fcm/send/dev'+Math.random().toString(36).slice(2);
    return cur={ endpoint:ep, options:{ applicationServerKey:o.applicationServerKey.buffer }, toJSON:()=>({ endpoint:ep, keys:{ p256dh:p, auth:a } }), unsubscribe:async()=>{ cur=null; return true; } }; }; })();"""
SEED = """if(!localStorage.getItem('t-set')){ localStorage.setItem('t-set','1'); localStorage.setItem('pv-progress', JSON.stringify({tea:{done:{teapot:{b:1,d:1}, macaron:{b:1,d:99999}}, star:{}, updatedAt:1}})); }"""
async def login(pg, em):
    await pg.click('#acctBtn'); await pg.fill('.mbox input[type=email]', em); await pg.click('.mbox button.primary'); await pg.wait_for_timeout(400)
    await pg.type('.mbox input.code', '123456'); await pg.press('.mbox input.code', 'Enter'); await pg.wait_for_timeout(2500)
async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        async def page(**k):
            ctx = await b.new_context(locale='th-TH', timezone_id='Asia/Bangkok', viewport={'width': 390, 'height': 844}, **k); await ctx.add_init_script(STUB + SEED)
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.route('https://oftzpfyydnmahkntucnj.supabase.co/**', fwd); return ctx, pg
        ctx, pg = await page(permissions=['notifications'])
        await pg.goto(SITE + '/app?from=push'); await pg.wait_for_timeout(1500); out['url'] = pg.url.replace(SITE, '')
        await pg.click('#remindLink'); out['signin'] = await pg.inner_text('#mbox'); await pg.click('#mbox button >> nth=0'); await pg.wait_for_timeout(200)
        await login(pg, 'kid@piccab.th')
        await pg.evaluate('navigator.serviceWorker.ready.then(()=>1)')
        await pg.click('#remindLink'); await pg.wait_for_selector('#remAt'); out['first'] = [await pg.input_value('#remAt'), await pg.locator('.remtest').count()]
        await pg.evaluate('window.__deny=true'); await pg.click('.rembox .primary'); await pg.wait_for_timeout(300); out['deny'] = await pg.inner_text('.remmsg'); await pg.evaluate('window.__deny=false')
        await pg.select_option('#remAt', '1110'); await pg.click('.rembox .primary'); await pg.wait_for_selector('.remtest', timeout=15000)
        out['on'] = await pg.inner_text('.remmsg'); out['opts'] = await pg.evaluate('window.__opts'); await pg.screenshot(path=shot('remind.png'))
        subs, prefs = fake('/rest/v1/push_subs'), fake('/rest/v1/push_prefs'); out['saved'] = [len(subs), subs[0]['endpoint'][:36], prefs[0]['at_min'], prefs[0]['tz'], prefs[0]['enabled'], prefs[0]['plan']['n'][:2], len(prefs[0]['plan']['n']), prefs[0]['plan']['names']]
        out['key_private'] = 'priv' in json.dumps(await pg.evaluate("Object.values(localStorage).join()"))
        await pg.click('.rembox .row button:text-is("ปิด")'); await pg.wait_for_timeout(300)
        # another choice of what to practise → the new numbers go when the app is left
        await pg.evaluate("localStorage.setItem('pv-focus', JSON.stringify({ids:['cat:idioms','mine'],at:Date.now()}))"); await pg.reload(); await pg.wait_for_timeout(9000)
        out['names'] = fake('/rest/v1/push_prefs')[0]['plan']['names']; out['home'] = await pg.inner_text('.fremind')
        # a push arrives
        out['real'] = await pg.evaluate('window.__real')
        cdp = await ctx.new_cdp_session(pg); regs = []; cdp.on('ServiceWorker.workerRegistrationUpdated', lambda e: regs.extend(e['registrations'])); await cdp.send('ServiceWorker.enable'); await pg.wait_for_timeout(500)
        rid = [r['registrationId'] for r in regs if not r['isDeleted']][0]
        await cdp.send('ServiceWorker.deliverPushMessage', {'origin': SITE, 'registrationId': rid, 'data': json.dumps({'title': '🔁 ถึงเวลาทบทวนคำศัพท์', 'body': 'วันนี้มีคำถึงรอบ 4 คำ', 'url': '/app?from=push'})}); await pg.wait_for_timeout(1200)
        out['shown'] = await pg.evaluate("navigator.serviceWorker.getRegistration('/').then(r=>r.getNotifications()).then(l=>l.map(n=>[n.title,n.body,n.tag,n.data.url]))")
        # blocked in the browser: how to allow it
        await pg.evaluate("window.__perm='denied'; document.querySelector('#remindLink').click()"); await pg.wait_for_timeout(300); out['blocked'] = await pg.inner_text('#mbox'); await pg.click('#mbox button >> nth=0'); await pg.evaluate("window.__perm='granted'")
        # off, on again, and off by signing out
        await pg.evaluate("document.querySelector('#remindLink').click()"); await pg.wait_for_selector('#remAt'); out['again'] = await pg.input_value('#remAt')
        if not await pg.locator('.remoff').count(): out['off'] = 'no button'
        else: await pg.click('.remoff'); await pg.wait_for_timeout(800); out['off'] = [len(fake('/rest/v1/push_subs')), fake('/rest/v1/push_prefs')[0]['enabled'], await pg.inner_text('.remmsg')]
        await pg.click('.rembox .primary'); await pg.wait_for_selector('.remtest', timeout=15000); out['on2'] = len(fake('/rest/v1/push_subs')); await pg.click('.rembox .row button:text-is("ปิด")'); await pg.wait_for_timeout(300)
        await pg.click('#acctBtn'); await pg.wait_for_timeout(300); out['acct'] = await pg.inner_text('#mbox'); await pg.click('.mbox button:has-text("ออกจากระบบ")'); await pg.wait_for_timeout(2500)
        out['signed_out'] = len(fake('/rest/v1/push_subs')); await ctx.close()
        # browsers that can't show one
        for k, ua in (('line', 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/130 Mobile Safari/537.36 Line/14.1'), ('ios', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1')):
            ctx, pg = await page(user_agent=ua); await pg.goto(SITE + '/app'); await pg.wait_for_timeout(1200); await login(pg, f'{k}@piccab.th'); await pg.click('#remindLink'); await pg.wait_for_timeout(300); out[k] = await pg.inner_text('#mbox'); await ctx.close()
        await b.close()
    check(out['url'] == '/app', 'opened from a reminder: the mark leaves the address', out['url'])
    check('เข้าสู่ระบบก่อน' in out['signin'], 'needs a sign-in', out['signin'])
    check(out['first'] == ['1140', 0] and 'อนุญาต' in out['deny'], '19:00 to start with; not allowed → says so', (out['first'], out['deny']))
    check('18:30' in out['on'] and out['opts'] == [True, 65], 'on at the chosen time', (out['on'], out['opts']))
    check(out['saved'] == [1, 'https://fcm.googleapis.com/fcm/send/', 1110, 'Asia/Bangkok', True, [1, 1], 15, []] and not out['key_private'], 'the device, the time and the words due are saved', out['saved'])
    check(out['names'] == ['idioms', 'ฉากของฉัน'] and '18:30' in out['home'], 'the groups being practised go into the reminder; home shows the time', (out['names'], out['home']))
    check(out['real'] != 'granted' or out['shown'] == [['🔁 ถึงเวลาทบทวนคำศัพท์', 'วันนี้มีคำถึงรอบ 4 คำ', 'piccab-daily', '/app?from=push']], 'a push is shown', out['shown'])
    check(out['again'] == '1110' and out['off'][:2] == [0, False] and out['on2'] == 1, 'off and on again', (out['again'], out['off'], out['on2']))
    check('18:30' in out['acct'] and out['signed_out'] == 0, 'in the account menu; signing out stops it on this device', (out['acct'][:200], out['signed_out']))
    check('ถูกปิดไว้' in out['blocked'] and 'อนุญาต' in out['blocked'], 'blocked: says how to allow it', out['blocked'])
    check('Chrome' in out['line'] and 'หน้าจอโฮม' in out['ios'], 'LINE and iPhone: what to do instead', (out['line'], out['ios']))
    finish('🔔 daily reminder', out, errs)
asyncio.run(main())
