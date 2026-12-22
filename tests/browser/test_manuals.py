# 📜 ตำราวิชา: a picture-library category is a manual (its scenes are the chapters). Start a chapter from the manual,
# then pass every word → 📖 ศิษย์, ★ every word → ⚔️ จอมยุทธ์, every word kept through its 7-day review → 🏯 ปรมาจารย์.
# A new title is celebrated; the learner picks which one to show (journey page, home tile).
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *

CATS = [{'id': 'phrasal-verbs', 'name_th': 'กริยาวลี (Phrasal Verbs)', 'name_en': 'Phrasal verbs', 'emoji': '🔗', 'sort': 130},
        {'id': 'animals', 'name_th': 'สัตว์', 'name_en': 'Animals', 'emoji': '🐾', 'sort': 10}]
def scene(gid, title, words):
    items = {f'{gid}i{k}': {'word': w, 'th': th, 'x': 20 + 200 * k, 'y': 40, 'w': 180, 'h': 120} for k, (w, th) in enumerate(words)}
    return {'id': gid, 'title': title, 'title_th': '', 'category': 'phrasal-verbs', 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1',
            'img_ver': 1, 'word_count': len(words), 'w': 1000, 'h': 300, 'items': items, 'sentence_count': len(words), 'wl': [[w, 'B1'] for w, _ in words]}
FULL = {'gv1': scene('gv1', 'Phrasal verbs: give', [('give up', 'ยอมแพ้'), ('give back', 'คืนให้')]),
        'gv2': scene('gv2', 'Phrasal verbs: put', [('put off', 'เลื่อนออกไป'), ('put on', 'สวมใส่')])}
LIST = {'categories': CATS, 'scenes': [{k: v for k, v in s.items() if k != 'items'} for s in FULL.values()]}
FULL = {k: {x: y for x, y in v.items() if x not in ('wl', 'sentence_count')} for k, v in FULL.items()}
PIC = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC')   # a plain 100×30 picture (PNG)

async def extra(r):
    u = r.request.url.split('?')[0]
    if u.endswith('/api/gallery'): return await r.fulfill(status=200, content_type='application/json', body=json.dumps(LIST))
    for gid, s in FULL.items():
        if u.endswith('/api/gallery/' + gid): return await r.fulfill(status=200, content_type='application/json', body=json.dumps(s))
        if u.endswith(f'/g/{gid}.webp') or u.endswith(f'/g/{gid}-t.webp'): return await r.fulfill(status=200, content_type='image/png', body=PIC)
    return False

# every word of both chapters: passed (b 1) / ★ / kept through the 7-day review (b 4)
SET = """(([kind])=>{ const gal=JSON.parse(localStorage.getItem('pv-gal')||'{}'), T=Math.floor((Date.now()-new Date().getTimezoneOffset()*60000)/86400000), P={};
  for(const [gid,sid] of Object.entries(gal)){ const done={}, star={};
    for(const k of [0,1]){ const id=gid+'i'+k; done[id]= kind==='kept' ? {b:4,d:T+14} : {b:1,d:T+1}; if(kind!=='passed') star[id]=true; }
    P[sid]={done, star, updatedAt:Date.now()}; }
  localStorage.setItem('pv-progress', JSON.stringify(P)); })"""

async def pops_of(pg, n=24):
    got = []
    for _ in range(n):
        await pg.wait_for_timeout(250)
        t = await pg.evaluate("(()=>{ const e=document.querySelector('.achpop.show'); return e ? e.innerText : null; })()")   # read at once: it may go away
        if t and t not in got: got.append(t)
    return got

async def to_list(pg):
    if await pg.locator('#manualsView .mback').count(): await pg.click('#manualsView .mback'); await pg.wait_for_timeout(200)
async def open_manual(pg):
    await to_list(pg); await pg.click('#manualsView .mcard'); await pg.wait_for_timeout(300)

async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        ctx = await b.new_context(locale='th-TH', viewport={'width': 1200, 'height': 900}, service_workers='block', timezone_id='Asia/Bangkok')
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', lambda r: app_route(r, extra=extra)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(2500)
        out['tile'] = await pg.inner_text('.hubs .tile.mtile')
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(800)
        out['cards'] = await pg.locator('#manualsView .mcard').all_inner_texts()
        await pg.screenshot(path=shot('man_list.png'))
        await pg.click('#manualsView .mcard'); await pg.wait_for_timeout(300)
        out['about'] = await pg.inner_text('#manualsView .mabout')                                  # before starting: what it holds
        out['rungs'] = [await pg.get_attribute(f'#manualsView .mrung >> nth={i}', 'class') for i in range(3)]
        out['go'] = await pg.inner_text('#manualsView .mgo')
        out['guide0'] = [await pg.locator('#manualsView details.mgwrap[open]').count(), await pg.inner_text('#manualsView .mguide'),
                         await pg.locator('#manualsView .mgstep.now').count()]                    # 🧭 open the first time, step 1 marked
        await pg.screenshot(path=shot('man_detail0.png'))
        await pg.click('#manualsView .mgo'); await pg.wait_for_timeout(1500)                       # adds chapter 1 and opens it
        out['opened'] = [await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('pv-gal')||'{}'))"), await pg.is_visible('#playView')]
        await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(500)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(500)
        out['remembered'] = await pg.locator('#manualsView .mladder').count()                     # back to the manual that was open
        out['guide1'] = await pg.locator('#manualsView details.mgwrap[open]').count()              # then folded
        out['about_folded'] = [await pg.locator('#manualsView details.mabwrap').count(), await pg.locator('#manualsView details.mabwrap[open]').count()]
        await open_manual(pg)
        await pg.click('#manualsView .mrow >> nth=1 >> button'); await pg.wait_for_timeout(1500)   # chapter 2: ➕ start
        out['mode_new'] = await pg.evaluate("document.querySelector('#modes button.on').dataset.mode")   # a new chapter: look at the words first
        await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(400); await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(400)
        out['row'] = await pg.inner_text('#manualsView .mrow >> nth=0')
        await pg.click('#manualsView .mrow >> nth=0 >> button'); await pg.wait_for_timeout(1200)        # a started one: the typing review, which counts
        out['mode_go'] = [await pg.evaluate("document.querySelector('#modes button.on').dataset.mode"), await pg.evaluate("document.querySelector('#toast').innerText")]
        out['both'] = sorted(await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('pv-gal')||'{}'))"))
        out['quiet'] = await pg.evaluate("localStorage.getItem('pv-titles')")                     # nothing earned yet
        # 📖 every word passed → ศิษย์, celebrated, shown
        await pg.evaluate(SET, ['passed']); await pg.reload(); await pg.wait_for_timeout(1500)
        out['pop1'] = await pops_of(pg, 64)
        out['t1'] = [await pg.evaluate("JSON.parse(localStorage.getItem('pv-title'))"), await pg.inner_text('.hubs .tile.mtile')]
        # 🏯 ★ and kept through the 7-day review → the top step at once
        await pg.evaluate(SET, ['kept']); await pg.reload(); await pg.wait_for_timeout(1500)
        out['pop3'] = await pops_of(pg, 64)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(800); await to_list(pg)
        out['mine'] = await pg.locator('#manualsView .mtitle').all_inner_texts()
        out['card3'] = await pg.get_attribute('#manualsView .mcard', 'class')
        await pg.click('#manualsView .mtitle >> nth=2'); await pg.wait_for_timeout(300)               # show 🏯
        out['shown'] = await pg.evaluate("JSON.parse(localStorage.getItem('pv-title'))")
        await open_manual(pg)
        out['done'] = [await pg.locator('#manualsView .mrung.got').count(), await pg.inner_text('#manualsView .mdone')]
        await pg.screenshot(path=shot('man_detail3.png'))
        await pg.evaluate("document.querySelector('#lvPill').click()"); await pg.wait_for_timeout(500)
        out['journey'] = await pg.inner_text('#journeyView .jtitle')
        # a phone: two tiles a row, the manual page fits
        await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(400)
        out['phone'] = await pg.evaluate("(()=>{ const t=[...document.querySelectorAll('.hubs .tile')].map(e=>Math.round(e.getBoundingClientRect().top)); return [t.length, new Set(t).size]; })()")
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(500); await pg.screenshot(path=shot('man_phone.png'), full_page=True)
        out['overflow'] = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        await b.close()
    check('ตำราวิชา' in out['tile'], 'home: a 📜 manuals tile', out['tile'])
    check(len(out['cards']) == 1 and 'กริยาวลี' in out['cards'][0] and '2 บท · 4 คำ' in out['cards'][0] and 'ยังไม่เริ่ม' in out['cards'][0], 'one manual per category with scenes (empty categories left out)', out['cards'])
    check(all(x in out['about'] for x in ['ม.1–3', 'give · put'.split(' · ')[0], 'put', 'give up, give back, put off, put on', '4 คำ', '4 ประโยคตัวอย่าง', 'ประมาณ 1 วัน']), 'about the manual: level, chapters, sample words, sentences, how long', out['about'])
    check(out['about_folded'] == [1, 0], 'once started, the about box folds away', out['about_folded'])
    check('ม.1–3' in out['cards'][0] and 'give up, give back, put off' in out['cards'][0], 'the card: level and a few words', out['cards'])
    check('now' in out['rungs'][0] and 'lock' in out['rungs'][1] and 'Phrasal verbs: give' in out['go'], 'three steps; the next chapter to start', (out['rungs'], out['go']))
    check(out['guide0'][0] == 1 and all(x in out['guide0'][1] for x in ['ขั้น 1 · ✓ ผ่าน', 'ขั้น 2 · ★ ได้ดาว', 'ขั้น 3 · 🏯 จำได้นาน', '⌨️ ทบทวน', '1 → 3 → 7 วัน', '➕ เริ่มบทแรกที่ยังไม่เริ่ม']) and out['guide0'][2] == 1 and out['guide1'] == 0,
          '🧭 the guide: open the first time, each step and how, a button for the next step; folded after', (out['guide0'], out['guide1']))
    check(out['mode_new'] == 'learn' and out['mode_go'][0] == 'quiz' and '✓' in out['mode_go'][1] and 'ผ่าน 0/2' in out['row'] and 'ดาว 0/2' in out['row'] and 'จำได้ 0/2' in out['row'],
          'a new chapter opens on the words; a started one on the typing review, with what counts; labelled counts', (out['mode_new'], out['mode_go'], out['row']))
    check(out['remembered'] == 1, 'the manual that was open opens again', out['remembered'])
    check(out['opened'] == [['gv1'], True] and out['both'] == ['gv1', 'gv2'], 'starting a chapter adds it to the library and opens it', (out['opened'], out['both']))
    check(out['quiet'] in (None, '{}'), 'nothing earned before practising', out['quiet'])
    check(any('ได้ฉายาใหม่' in x and 'ศิษย์แห่งกริยาวลี' in x for x in out['pop1']) and out['t1'][0] == 'phrasal-verbs:1' and 'ศิษย์แห่งกริยาวลี' in out['t1'][1], 'every word passed: 📖 title, celebrated and shown', (out['pop1'], out['t1']))
    check(any('ปรมาจารย์แห่งกริยาวลี' in x for x in out['pop3']) and len(out['mine']) == 3 and 'done' in out['card3'], '★ and the 7-day review on every word: 🏯 (all three titles)', (out['pop3'], out['mine'], out['card3']))
    check(out['shown'] == 'phrasal-verbs:3' and out['done'][0] == 3 and 'สำเร็จวิชา' in out['done'][1] and 'ปรมาจารย์แห่งกริยาวลี' in out['journey'], 'pick the title to show; the journey page shows it', (out['shown'], out['done'], out['journey']))
    check(out['phone'] == [4, 2] and not out['overflow'], 'phone: tiles two a row; the page fits', (out['phone'], out['overflow']))
    finish('manuals and titles', out, errs)
asyncio.run(main())
