# 🎤 Answering "today's review" by voice: a button and Space; the next word listens by itself; the first try heard wrong
# costs nothing; typing or closing ends it; not where nothing can listen, and not for dictation.
import asyncio, json
from playwright.async_api import async_playwright
from common import *
FAKE = """window.__said=[]; window.__starts=0; if(window.speechSynthesis) speechSynthesis.speak=u=>__said.push(u.text);
class FakeSR{ start(){ window.__starts++; window.__on=true; window.__lang=this.lang; const t=window.__next; if(t==='hold') return;
    if(t==='denied'||t==null){ setTimeout(()=>{ if(!window.__on) return; window.__on=false; this.onerror&&this.onerror({error:t?'not-allowed':'no-speech'}); this.onend&&this.onend(); },60); return; }
    setTimeout(()=>{ if(!window.__on) return; window.__on=false; const r=[].concat(t).map(x=>({transcript:x})); r.isFinal=true; this.onresult&&this.onresult({results:[r]}); this.onend&&this.onend(); },150); }
  stop(){ window.__on=false; this.onend&&this.onend(); } abort(){ window.__on=false; } }
if(!window.__noSR){ window.SpeechRecognition=FakeSR; window.webkitSpeechRecognition=FakeSR; } else { delete window.SpeechRecognition; delete window.webkitSpeechRecognition; }"""
PIC = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC'
WORDS = [('break up', 'เลิกรากัน', []), ('old-fashioned', 'ล้าสมัย', []), ('happy', 'มีความสุข', ['glad'])]
SC = {'id': 's1own', 'name': 'Mix', 'w': 1000, 'h': 300, 'img': PIC, 'updatedAt': 1, 'items': {f'a{i}': {'word': w, 'th': th, 'alts': al, 'x': 20 + 300 * i, 'y': 40, 'w': 260, 'h': 120} for i, (w, th, al) in enumerate(WORDS)}}
SAY = {'เลิกรากัน': 'break up', 'ล้าสมัย': 'old fashioned', 'มีความสุข': 'I am glad'}
async def route(r):
    u = r.request.url
    if u.endswith('/vendor/supabase-2.119.0.js'): return await r.fulfill(status=200, content_type='application/javascript', body=SBJS)
    if u.endswith('/i18n/en.js'): return await r.fulfill(status=200, content_type='application/javascript', body=EN)
    if u.endswith('/api/health'): return await r.fulfill(status=200, content_type='application/json', body='{"ai":false}')
    if 'supabase.co' in u: return await r.fulfill(status=404, body='{}')
    return await page_or_built(r)
async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        async def page(nosr=False, mobile=False, ui=None, ok=True):
            ctx = await b.new_context(locale='th-TH', viewport={'width': 390, 'height': 844} if mobile else {'width': 1100, 'height': 860}, service_workers='block', **({'is_mobile': True, 'has_touch': True} if mobile else {}))
            seed = {'pv-scenes2': [SC], 'pv-progress': {'s1own': {'updatedAt': 1, 'star': {}, 'done': {f'a{i}': {'b': 2, 'd': 100} for i in range(3)}}}, **({'pv-mic-ok': True} if ok else {}), **({'pv-ui': ui} if ui else {})}
            await ctx.add_init_script(('window.__noSR=true;' if nosr else '') + FAKE + "if(!localStorage.getItem('pv-progress')) for(const [k,v] of Object.entries(%s)) localStorage.setItem(k, JSON.stringify(v));" % json.dumps(seed))
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.set_default_timeout(9000)
            await pg.route('**/*', route); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(700)
            await pg.click('.tile.srs.due'); await pg.wait_for_timeout(400); return pg
        async def answer(pg):      # what the card asks for
            await pg.evaluate("window.__k=null")
            i = await pg.evaluate("(()=>{ const x=+document.querySelector('.rv-pic svg rect, .rv-pic svg path').getAttribute('d')?.match(/[\\d.]+/)?.[0]||0; return x })()")
            return WORDS[min(2, int(i // 300))]
        msg = lambda pg: pg.inner_text('#rvMsg')
        # first time: what happens with the sound, then it listens
        pg = await page(ok=False); w = await answer(pg); out['btn'] = ' '.join((await pg.inner_text('#rvMic')).split()); await pg.screenshot(path=shot('review_speak.png'))
        await pg.click('#rvMic'); await pg.wait_for_timeout(150); out['intro'] = await pg.inner_text('#rvMicInfo'); out['still'] = [await pg.locator('.rvbox #rvIn').count(), await pg.evaluate('__starts')]
        await pg.evaluate("window.__next='banana'"); await pg.click('#rvMicInfo button'); await pg.wait_for_timeout(400); out['wrong1'] = await msg(pg)
        # Space with the box empty; the first one heard wrong was free: still ★
        await pg.evaluate("t=>window.__next=t", SAY[w[1]]); await pg.focus('#rvIn'); await pg.keyboard.press('Space'); await pg.wait_for_timeout(350); out['right'] = [await msg(pg), await pg.input_value('#rvIn')]
        # the next word listens by itself; Space stops it; twice wrong: no ★
        await pg.evaluate("window.__next='hold'"); await pg.wait_for_timeout(1800); out['auto'] = [await pg.inner_text('.rv-n'), await pg.get_attribute('#rvMic', 'aria-pressed')]; await pg.screenshot(path=shot('review_speak_on.png'))
        await pg.keyboard.press('Space'); await pg.wait_for_timeout(100); out['stop'] = [await pg.get_attribute('#rvMic', 'aria-pressed'), await msg(pg)]
        w = await answer(pg); await pg.evaluate("window.__next='banana'")
        for _ in range(2): await pg.keyboard.press('Space'); await pg.wait_for_timeout(350)
        out['wrong2'] = await msg(pg); await pg.evaluate("t=>window.__next=t", SAY[w[1]]); await pg.keyboard.press('Space'); await pg.wait_for_timeout(350); out['right2'] = await msg(pg)
        # typing ends it: Space is a space again, and the word after does not listen
        await pg.evaluate("window.__next='hold'"); await pg.wait_for_timeout(1800); n = await pg.evaluate('__starts'); w = await answer(pg)
        await pg.focus('#rvIn'); await pg.keyboard.type(w[0][:4] + ' x'); out['typing'] = [await pg.get_attribute('#rvMic', 'aria-pressed'), await pg.input_value('#rvIn') == w[0][:4] + ' x', await pg.evaluate('__starts') == n]
        await pg.fill('#rvIn', w[0]); await pg.press('#rvIn', 'Enter'); await pg.wait_for_timeout(1700); out['end'] = [await pg.locator('.rv-end').count(), await pg.evaluate('__on')]
        out['prog'] = await pg.evaluate("(()=>{ const p=JSON.parse(localStorage.getItem('pv-progress')).s1own; return [Object.keys(p.done).length, Object.keys(p.star).length, Object.values(p.done).map(x=>x.b).sort()]; })()")
        # a phone: no keyboard while answering by voice; closing stops the microphone
        pg = await page(mobile=True); await pg.evaluate("window.__next='hold'"); await pg.tap('#rvMic'); await pg.wait_for_timeout(150); out['phone'] = [await pg.evaluate("document.activeElement.id!=='rvIn'"), await pg.evaluate('__on'), await pg.evaluate("document.documentElement.scrollWidth")]
        await pg.screenshot(path=shot('review_speak_phone.png')); w = await answer(pg); await pg.tap('#rvMic'); await pg.evaluate("t=>window.__next=t", SAY[w[1]]); await pg.tap('#rvMic'); await pg.wait_for_timeout(250); await pg.evaluate("window.__next='hold'"); await pg.wait_for_timeout(1800)
        out['phone2'] = [await pg.inner_text('.rv-n'), await pg.evaluate("document.activeElement.id!=='rvIn'"), await pg.evaluate('__on')]
        await pg.click('.rv-top .x'); await pg.wait_for_timeout(150); out['closed'] = await pg.evaluate('__on')
        # not allowed; nothing that can listen; English
        pg = await page(); await pg.evaluate("window.__next='denied'"); await pg.click('#rvMic'); await pg.wait_for_timeout(200); out['denied'] = await msg(pg)
        pg = await page(nosr=True); out['nosr'] = await pg.locator('#rvMic').count()
        pg = await page(ui='en'); await pg.evaluate("window.__next='banana'"); await pg.click('#rvMic'); await pg.wait_for_timeout(350); t = await pg.inner_text('#mbox'); out['en'] = ['Say the answer' in t, 'Heard “banana”' in t]
        await b.close()
    check(out['btn'].startswith('🎤 พูดคำตอบ'), 'a 🎤 button in the review', out['btn'])
    check('ไม่เก็บเสียง' in out['intro'] and out['still'] == [1, 0], 'first time: where the sound goes, in the same box', (out['intro'], out['still']))
    check(out['wrong1'] == 'ได้ยินว่า “banana” ลองพูดอีกครั้ง' and '★' in out['right'][0], 'says what it heard; the first wrong one is free', (out['wrong1'], out['right']))
    check(out['auto'] == ['2/3', 'true'] and out['stop'][0] == 'false', 'the next word listens by itself, Space stops it', (out['auto'], out['stop']))
    check('ยังไม่ตรง' in out['wrong2'] and '✓' in out['right2'] and '★' not in out['right2'], 'wrong twice: right without ★', (out['wrong2'], out['right2']))
    check(out['typing'] == ['false', True, True] and out['end'] == [1, False], 'typing ends the voice', (out['typing'], out['end']))
    check(out['prog'] == [3, 2, [1, 3, 3]], 'counts like typing', out['prog'])
    check(out['phone'] == [True, True, 390] and out['phone2'] == ['2/3', True, True] and out['closed'] is False, 'phone: no keyboard by voice; closing stops it', (out['phone'], out['phone2'], out['closed']))
    check('อนุญาตให้ใช้ไมโครโฟน' in out['denied'] and out['nosr'] == 0 and out['en'] == [True, True], 'not allowed, cannot listen, English', (out['denied'], out['nosr'], out['en']))
    finish('🎤 review by voice', out, errs)
asyncio.run(main())
