# 🎤 Saying the sentence in the sentence game (level 1): the words said right, in order, move into the line; go on by
# speaking or tapping; ★ like ordering by hand, but not after listening to it; no button where nothing can listen.
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *
# __next: a list of steps; each step = the guesses heard so far ([…] final) — the last one ends it
FAKE = """window.__said=[]; if(window.speechSynthesis) speechSynthesis.speak=u=>__said.push(u.text);
class FakeSR{ start(){ window.__on=true; window.__lang=this.lang; const t=window.__next; if(t==='hold') return; if(t==null){ setTimeout(()=>{ this.onerror&&this.onerror({error:'no-speech'}); this.onend&&this.onend(); },80); return; }
    t.forEach((g,i)=>setTimeout(()=>{ if(!window.__on) return; const r=g.map(x=>({transcript:x})); r.isFinal=i===t.length-1; this.onresult&&this.onresult({results:[r]}); if(r.isFinal){ window.__on=false; this.onend&&this.onend(); } }, 150*(i+1))); }
  stop(){ window.__on=false; this.onend&&this.onend(); } abort(){ window.__on=false; window.__aborts=(window.__aborts||0)+1; } }
if(!window.__noSR){ window.SpeechRecognition=FakeSR; window.webkitSpeechRecognition=FakeSR; } else { delete window.SpeechRecognition; delete window.webkitSpeechRecognition; }"""
S = {'en': 'He wants to break a record in the 100-metre race.', 'th': 'เขาอยากทำลายสถิติในการวิ่ง 100 เมตร', 'words': ['record']}
PIC = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC'
SC = {'id': 's1own', 'name': 'Sport', 'w': 1000, 'h': 300, 'img': PIC, 'items': {f'a{i}': {'word': w, 'th': 'ก', 'x': 20 + 200 * i, 'y': 40, 'w': 180, 'h': 120} for i, w in enumerate(['record', 'race', 'metre'])}, 'sentences': [S, {**S, 'en': 'The race is on the hill.', 'words': ['race']}], 'updatedAt': 1}
async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        async def game(ui=None, nosr=False, w=390):
            ctx = await b.new_context(locale='th-TH', viewport={'width': w, 'height': 844}, service_workers='block')
            await ctx.add_init_script(('window.__noSR=true;' if nosr else '') + FAKE + "Math.random=()=>0.999; for(const [k,v] of Object.entries(%s)) if(!localStorage.getItem(k)) localStorage.setItem(k, JSON.stringify(v));" % json.dumps({'pv-scenes2': [SC], 'pv-scene': 's1own', **({'pv-ui': ui} if ui else {})}))
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.route('**/*', lambda r: app_route(r)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(700)
            await pg.click('#bnav [data-view=library]' if w < 600 else '.mainnav [data-view=library]'); await pg.wait_for_timeout(300); await pg.locator('#libList .lcard:has-text("Sport")').click(); await pg.wait_for_timeout(300); await pg.click('#mbox .modebtn.primary'); await pg.wait_for_timeout(500)
            await pg.click('#modes button[data-mode="sent"]'); await pg.wait_for_timeout(300); return ctx, pg
        line = lambda pg: pg.evaluate("[...document.querySelectorAll('.sline .stile')].map(e=>e.innerText).join(' ')")
        say = lambda pg, steps: pg.evaluate("s=>{ window.__next=s; }", steps)
        async def restart(pg, first):
            for _ in range(8):       # until the wanted sentence comes first
                if first in await pg.inner_text('.spool'): return
                await pg.click('.srow button:has-text("ข้าม")'); await pg.wait_for_timeout(150); await pg.click('.srow .primary'); await pg.wait_for_timeout(200)
                if await pg.locator('#mbox button').count() and await pg.is_visible('#modal'): await pg.evaluate("document.querySelector('#modal').click()"); await pg.wait_for_timeout(200)
                if await pg.locator('.sentgame.done .primary').count(): await pg.click('.sentgame.done .primary'); await pg.wait_for_timeout(200)
        ctx, pg = await game(); await restart(pg, '100-metre')
        await say(pg, [['he wants to break']]); await pg.click('.smic'); await pg.wait_for_timeout(200); out['intro'] = await pg.inner_text('#mbox'); await pg.click('#mbox .primary'); await pg.wait_for_timeout(400)
        out['part'] = [await line(pg), await pg.inner_text('.smsg'), await pg.inner_text('.sheard'), await pg.locator('.spool .stile').count(), await pg.evaluate('__lang')]; await pg.screenshot(path=shot('say_part.png'))
        # nothing right: not a miss, what is in place stays; the second time it says to tap the word
        await say(pg, [['banana']]); await pg.click('.smic'); await pg.wait_for_timeout(350); a = await pg.inner_text('.smsg'); await pg.click('.smic'); await pg.wait_for_timeout(350); out['no'] = [a, await pg.inner_text('.smsg'), await line(pg)]
        # a word by hand, then a wrong one by hand, then go on speaking: only the right start stays
        await pg.click('.spool .stile:text-is("a")'); await pg.click('.spool .stile:text-is("in")'); await pg.wait_for_timeout(100); out['hand'] = await line(pg)
        await say(pg, 'hold'); await pg.click('.smic'); await pg.wait_for_timeout(150); out['listening'] = [await line(pg), await pg.inner_text('.smic'), await pg.get_attribute('.smic', 'aria-pressed'), await pg.inner_text('.smsg')]; await pg.screenshot(path=shot('say_on.png'))
        await pg.click('.shead .say'); await pg.wait_for_timeout(150); out['listen_stops'] = [await pg.get_attribute('.smic', 'aria-pressed'), await pg.evaluate('__said.length')]      # the app's own voice must not be heard
        await say(pg, [['a record'], ['record in the 100 meter', 'x'], ['record in a 100 meter race', 'y']]); await pg.click('.smic'); await pg.wait_for_timeout(700)
        out['done'] = [await line(pg), await pg.inner_text('.smsg'), await pg.inner_text('.shead .pill')]; await pg.screenshot(path=shot('say_done.png'))
        await pg.wait_for_timeout(2300); await ctx.close()
        # at once, without listening first: ★
        ctx, pg = await game(); await restart(pg, 'hill'); await pg.evaluate("localStorage.setItem('pv-mic-ok','true')"); await say(pg, [['the race'], ['the race is on the hill']]); await pg.click('.smic'); await pg.wait_for_timeout(150)
        if await pg.is_visible('#modal'): await pg.click('#mbox .primary')
        await pg.wait_for_timeout(600); out['star'] = await pg.inner_text('.smsg'); await pg.wait_for_timeout(2600)
        if await pg.is_visible('#modal'): await pg.evaluate("document.querySelector('#modal').click()"); await pg.wait_for_timeout(300)
        if await pg.locator('.sentgame.done .primary').count(): await pg.click('.sentgame.done .primary'); await pg.wait_for_timeout(300)
        # nothing heard; leaving stops the microphone
        out['cat'] = ' '.join((await pg.inner_text('#catbar')).split())
        if await pg.locator('.smic').count():
            await pg.evaluate("window.__next=null"); await pg.keyboard.press('Space'); await pg.wait_for_timeout(250); out['silent'] = await pg.inner_text('#toast')
            await say(pg, 'hold'); await pg.click('#modes button[data-mode="sent"]'); await pg.wait_for_timeout(200); k0 = await pg.inner_text('.spool')      # the tab keeps the focus: Space must not press it again
            await pg.keyboard.press('Space'); await pg.wait_for_timeout(100); out['space'] = [await pg.get_attribute('.smic', 'aria-pressed'), await pg.inner_text('.spool') == k0, await pg.is_visible('.smic .kspace')]
            await pg.keyboard.press('Space'); await pg.wait_for_timeout(100); out['space'].append(await pg.get_attribute('.smic', 'aria-pressed'))
            await pg.locator('.spool .stile').first.focus(); await pg.keyboard.press('Tab'); await pg.keyboard.press('Space'); await pg.wait_for_timeout(100); out['space'].append(await pg.locator('.sline .stile').count())      # reached with Tab: Space presses that word
            await pg.click('.smic'); await pg.wait_for_timeout(100); n = await pg.evaluate('window.__aborts||0'); await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(200); out['leave'] = await pg.evaluate('window.__aborts||0') - n
        out['usage'] = await pg.evaluate("(JSON.parse(localStorage.getItem('pv-usage')||'{}').events||{}).sent_speak"); await ctx.close()
        ctx, pg = await game(nosr=True); out['nosr'] = [await pg.locator('.smic').count(), await pg.locator('.spool .stile').count() > 3]; await ctx.close()
        ctx, pg = await game('en'); left = set(await pg.evaluate(THAI_LEFT)); await pg.evaluate("localStorage.setItem('pv-mic-ok','true')"); await say(pg, [['banana']]); await pg.click('.smic'); await pg.wait_for_timeout(200)
        left |= set(await pg.evaluate(THAI_LEFT)); await pg.click('#mbox .primary') if await pg.is_visible('#modal') else None; await pg.wait_for_timeout(400); left |= set(await pg.evaluate(THAI_LEFT)); out['en'] = sorted(left); await ctx.close()
        ctx, pg = await game(w=1200); await pg.screenshot(path=shot('say_wide.png')); await ctx.close(); await b.close()
    check('พูดทั้งประโยค' in out['intro'] and 'ไม่เก็บเสียง' in out['intro'], 'the first time: what to do, and about the sound', out['intro'])
    check(out['part'][0] == 'He wants to break' and '4/10' in out['part'][1] and 'he wants to break' in out['part'][2] and out['part'][3] == 6 and out['part'][4].startswith('en-'), 'the words said move into the line', out['part'])
    check('ยังไม่ตรง' in out['no'][0] and 'แตะคำต่อไปเอง' in out['no'][1] and out['no'][2] == 'He wants to break', 'not heard right: nothing lost, tap instead', out['no'])
    check(out['hand'] == 'He wants to break a in' and out['listening'][0] == 'He wants to break a' and 'กำลังฟัง' in out['listening'][1] and out['listening'][2] == 'true', 'speaking goes on from the right start', (out['hand'], out['listening']))
    check(out['listen_stops'] == ['false', 1], '🔊 turns the microphone off', out['listen_stops'])
    check(out['done'][0] == S['en'] and out['done'][1] == '✓ ถูกต้อง' and '★ 0' in out['done'][2], 'complete; no ★ after listening to it', out['done'])
    check(out['star'] == '✓ ถูกต้อง ได้ ★', 'said at once: ★', out['star'])
    check('ไม่ได้ยินเสียง' in out.get('silent', '') and out.get('leave', 0) >= 1 and out['usage'] == 1, 'nothing heard; leaving turns it off', (out.get('silent'), out.get('leave'), out['usage']))
    check('ประโยคชุดนี้' in out['cat'] and '50%' in out['cat'] and 'ได้ ★ 1/2 ประโยค · เหลืออีก 1' in out['cat'], 'how far: sentences got with ★', out['cat'])
    check(out['space'] == ['true', True, True, 'false', 1], 'Space = 🎤, again to stop; not for a button reached with Tab', out['space'])
    check(out['nosr'] == [0, True], 'a browser that cannot listen: no button, the game as before', out['nosr'])
    check(not out['en'], 'English menus: no Thai left', out['en'])
    finish('🎤 say the sentence', out, errs)
asyncio.run(main())
