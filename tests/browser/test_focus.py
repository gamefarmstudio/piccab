# 🎯 What I'm practising: choose groups (manuals, my own scenes) → home, the words due for review and new words keep to
# them, the other groups' due words stay one tap away; "continue" goes to the chapter practised last; works offline.
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *

CATS = [{'id': 'idioms', 'name_th': 'สำนวน (Idioms)', 'name_en': 'Idioms', 'emoji': '💬', 'sort': 1}, {'id': 'synonyms', 'name_th': 'คำเหมือน (Synonyms)', 'name_en': 'Synonyms', 'emoji': '🧩', 'sort': 2}]
def scene(gid, cat, title, words):
    items = {f'{gid}i{n}': {'word': w, 'th': 'ก', 'x': 20 + 200 * n, 'y': 40, 'w': 180, 'h': 120} for n, w in enumerate(words)}
    return {'id': gid, 'title': title, 'title_th': '', 'category': cat, 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1', 'img_ver': 1, 'word_count': len(words),
            'w': 1000, 'h': 300, 'items': items, 'sentence_count': 0, 'wl': [[w, 'B1'] for w in words]}
LIB = [scene(f'idiom{k}aa', 'idioms', f'Idioms: part {k}', [f'idiom {k}{c}' for c in 'abc']) for k in 'uvwxyz'] + [scene('synon1aa', 'synonyms', 'Synonyms: one', ['glad', 'huge', 'tiny'])]
PIC = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC')
async def extra(r):
    u = r.request.url.split('?')[0]
    if u.endswith('/api/gallery'): return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'categories': CATS, 'scenes': [{k: v for k, v in s.items() if k != 'items'} for s in LIB]}))
    for s in LIB:
        if u.endswith('/api/gallery/' + s['id']): return await r.fulfill(status=200, content_type='application/json', body=json.dumps({k: v for k, v in s.items() if k != 'wl'}))
        if u.endswith(f"/g/{s['id']}.webp") or u.endswith(f"/g/{s['id']}-t.webp"): return await r.fulfill(status=200, content_type='image/png', body=PIC)
    return False
IMG = 'data:image/png;base64,' + base64.b64encode(PIC).decode()
def copy(sid, g): return {'id': sid, 'name': g['title'], 'w': 1000, 'h': 300, 'items': g['items'], 'img': IMG, 'updatedAt': 1, 'meta': {'gal': g['id'], 'gv': 1}}
G = {g['id']: g for g in LIB}
OWN = {'id': 'sOwn', 'name': 'My kitchen', 'w': 1000, 'h': 300, 'img': IMG, 'updatedAt': 1, 'items': {'o1': {'word': 'kettle', 'th': 'กาน้ำ', 'x': 20, 'y': 40, 'w': 180, 'h': 120}, 'o2': {'word': 'spoon', 'th': 'ช้อน', 'x': 220, 'y': 40, 'w': 180, 'h': 120}}}
D = lambda *ids: {'done': {i: {'b': 1, 'd': 1} for i in ids}, 'star': {}, 'updatedAt': 1}      # passed, due long ago
SEED = {'pv-scenes2': [copy('sU', G['idiomuaa']), copy('sW', G['idiomwaa']), copy('sSyn', G['synon1aa']), OWN],
        'pv-progress': {'sU': D('idiomuaai0'), 'sW': D('idiomwaai0', 'idiomwaai1'), 'sSyn': D('synon1aai0', 'synon1aai1', 'synon1aai2'), 'sOwn': D('o1')},
        'pv-gal': {'idiomuaa': 'sU', 'idiomwaa': 'sW', 'synon1aa': 'sSyn'}, 'pv-galv': {'sU': 1, 'sW': 1, 'sSyn': 1}, 'pv-recent': {'sU': 1000, 'sW': 3000, 'sSyn': 4000, 'sOwn': 2000}, 'pv-titles': {}}

async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        async def page(ui=None, offline=False, seed=SEED, w=390, h=844):
            ctx = await b.new_context(locale='th-TH', viewport={'width': w, 'height': h}, service_workers='block', timezone_id='Asia/Bangkok')
            await ctx.add_init_script("if(!localStorage.getItem('t-set')){ localStorage.setItem('t-set','1'); for(const [k,v] of Object.entries(%s)) localStorage.setItem(k, JSON.stringify(v)); }" % json.dumps({**seed, **({'pv-ui': ui} if ui else {})}))
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            async def ex(r):
                if offline and '/api/gallery' in r.request.url: return await r.abort()
                return await extra(r)
            await pg.route('**/*', lambda r: app_route(r, extra=ex)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(1500); return pg
        home = lambda pg: pg.evaluate("document.querySelector('#homeBtn').click()")
        due = lambda pg: pg.inner_text('#homeView .tile.srs.due .num')
        pg = await page()
        out['before'] = [await pg.locator('.fpick').count(), await pg.locator('.cont').count(), await due(pg)]
        await pg.click('.fpick'); await pg.wait_for_selector('.fpickbox')
        out['picker'] = [' '.join(t.split()) for t in await pg.locator('.fopt').all_inner_texts()]; await pg.screenshot(path=shot('focus_pick.png'))
        await pg.check('.fopt input[data-id="cat:idioms"]'); out['save'] = await pg.inner_text('.fpickbox .primary'); await pg.click('.fpickbox .primary'); await pg.wait_for_timeout(500)
        out['row'] = ' '.join((await pg.inner_text('.frow')).split()); out['rows'] = await pg.locator('.frow').count()
        out['after'] = [await pg.locator('.fpick').count(), await pg.locator('.cont').count(), await due(pg), await pg.inner_text('.tile.fresh .num'), await pg.inner_text('.fother')]
        out['recent'] = await pg.locator('#homeView .grid .card b').all_inner_texts()
        await pg.screenshot(path=shot('focus_home.png'), full_page=True)
        out['fits'] = not await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        # the review holds only words of the group, to its end
        await pg.click('#homeView .tile.srs.due'); seen = []
        for _ in range(3):
            await pg.wait_for_selector('#rvIn'); seen.append(await pg.inner_text('.rv-from')); await pg.click('.rv-skip'); await pg.wait_for_timeout(150)
        out['seen'] = sorted(seen); out['end'] = await pg.inner_text('.rv-end'); await pg.click('.rv-end button >> nth=0'); await pg.wait_for_timeout(400); await pg.click('.fother'); await pg.wait_for_selector('#rvIn'); out['others_n'] = await pg.inner_text('.rv-n'); await pg.click('.rv-top .x'); await pg.wait_for_timeout(300)
        # continue: the chapter practised last (part w), not the first one not finished (part u)
        await pg.click('.fgo'); await pg.wait_for_timeout(1000); out['go'] = [await pg.inner_text('#curName'), await pg.evaluate("document.querySelector('#modes button.on').dataset.mode")]
        out['cat'] = ' '.join((await pg.inner_text('#catbar')).split()); await pg.screenshot(path=shot('catbar.png'))
        await home(pg); await pg.wait_for_timeout(400)
        # the manual: chosen, and what is in progress first
        await pg.click('.frow .fname'); await pg.wait_for_timeout(500)
        out['man'] = [await pg.inner_text('.mfocus'), await pg.locator('.mopen .mrow .grow > b').all_inner_texts(), await pg.locator('.mchapters:not(.mopen) .mrow').count(), await pg.inner_text('.mgo')]
        await pg.screenshot(path=shot('focus_manual.png'))
        await pg.click('.mfocus'); out['off'] = await pg.evaluate("JSON.parse(localStorage.getItem('pv-focus')).ids"); await home(pg); await pg.wait_for_timeout(400)
        out['all_again'] = [await pg.locator('.fpick').count(), await due(pg)]
        # my own scenes too
        await pg.click('.fpick'); await pg.wait_for_selector('.fpickbox'); await pg.check('.fopt input[data-id="mine"]'); await pg.check('.fopt input[data-id="cat:synonyms"]'); await pg.click('.fpickbox .primary'); await pg.wait_for_timeout(500)
        out['two'] = [[' '.join(t.split()) for t in await pg.locator('.frow').all_inner_texts()], await due(pg)]
        await pg.reload(); await pg.wait_for_timeout(1500); out['kept'] = [await pg.locator('.frow').count(), await due(pg)]
        saved = {k: await pg.evaluate("k=>JSON.parse(localStorage.getItem(k))", k) for k in ('pv-focus', 'pv-galcat')}; await pg.context.close()
        # offline: the same groups, by name
        pg = await page(offline=True, seed={**SEED, **saved}); out['offline'] = [[' '.join(t.split()) for t in await pg.locator('.frow').all_inner_texts()], await due(pg)]; await pg.context.close()
        # English
        pg = await page('en', seed={**SEED, 'pv-focus': {'ids': ['cat:idioms', 'mine'], 'at': 1}}); left = set(await pg.evaluate(THAI_LEFT)); await pg.click('.fchange'); await pg.wait_for_selector('.fpickbox'); left |= set(await pg.evaluate(THAI_LEFT))
        out['en_left'] = sorted(left); await pg.context.close()
        pg = await page(w=1200, h=900, seed={**SEED, 'pv-focus': {'ids': ['cat:idioms', 'cat:synonyms'], 'at': 1}}); await pg.screenshot(path=shot('focus_desktop.png')); await pg.context.close()
        # one more word right: the category's % moves
        q = await page(seed={**SEED, 'pv-focus': {'ids': ['cat:idioms'], 'at': 1}}); await q.click('.fgo'); await q.wait_for_timeout(1000)
        await q.click('#modes button[data-mode="quiz"]'); await q.evaluate("document.querySelector('#chips .chip:not(.done)').click()")
        await q.fill('#qin', 'idiom wc'); await q.press('#qin', 'Enter'); await q.wait_for_timeout(600); out['cat2'] = ' '.join((await q.inner_text('#catbar')).split())
        # the sentence game: ★ sentences of the whole category, counted as soon as one is right; half-way says so
        for g in LIB:
            if g['id'] in ('idiomuaa', 'idiomwaa'): g['sentence_count'] = 2; g['sentences'] = [{'en': f'My idiom {g["id"][5]}{c} works.', 'th': 'ก', 'words': [f'idiom {g["id"][5]}{c}']} for c in 'ab']
        q = await page(w=1200, h=900, seed={**SEED, 'pv-focus': {'ids': ['cat:idioms'], 'at': 1}, 'pv-sentbest': {'sU': {'stars': 1, 'n': 2}}}); await q.click('.fgo'); await q.wait_for_timeout(1200)
        await q.click('#modes button[data-mode="sent"]'); await q.wait_for_timeout(300); out['s1'] = ' '.join((await q.inner_text('#catbar')).split())
        for w in (('my',), ('idiom',), ('wa', 'wb'), ('works',)):      # the tiles are shuffled
            t = q.locator('.spool .stile'); n = [i for i, x in enumerate(await t.all_inner_texts()) if x.strip(' .').lower() in w]; await t.nth(n[0]).click(); await q.wait_for_timeout(60)
        if await q.locator('.sentgame .primary:not(.smic)').count(): await q.click('.sentgame .primary:not(.smic)')
        await q.wait_for_timeout(1900); out['s2'] = ' '.join((await q.inner_text('#catbar')).split()); await q.screenshot(path=shot('catbar_sent.png'))
        # 🟢 🟡 🟠 ⚪ 🏯 how well each set is known: in the manual (with a filter), as dots, on cards
        def P(g, done, star, box=1, due=99999): return {'done': {f'{g}i{i}': {'b': box, 'd': due} for i in range(done)}, 'star': {f'{g}i{i}': True for i in range(star)}, 'updatedAt': 1}
        LV = {**SEED, 'pv-scenes2': [copy('s' + k.upper(), G[f'idiom{k}aa']) for k in 'uvwx'], 'pv-gal': {f'idiom{k}aa': 's' + k.upper() for k in 'uvwx'}, 'pv-galv': {'s' + k: 1 for k in 'UVWX'}, 'pv-focus': {'ids': ['cat:idioms'], 'at': 1},
              'pv-progress': {'sU': P('idiomuaa', 3, 3, 5), 'sV': P('idiomvaa', 3, 3), 'sW': P('idiomwaa', 2, 1, 1, 1), 'sX': P('idiomxaa', 3, 1)}}
        for ui in (None, 'en'):
            q = await page(ui=ui, seed=LV)
            if not ui: out['cards'] = [' '.join(t.split()) for t in await q.locator('#homeView .card .lvb').all_inner_texts()]
            await q.click('.fgo'); await q.wait_for_timeout(1200)
            if not ui: out['dots'] = await q.evaluate("[...document.querySelectorAll('#catbar .lvdots i')].map(i=>i.className)")
            bar = await q.inner_text('#catbar'); await q.click('.cbcat'); await q.wait_for_timeout(400)
            if ui: out['lv_en'] = [x for x in (bar + await q.inner_text('#manualsView')).split('\n') if any('\u0e00' <= c <= '\u0e7f' for c in x)]; continue
            rows = await q.evaluate("[...document.querySelectorAll('.mrow')].map(r=>[r.querySelector('.mno').textContent, r.querySelector('.mlv').innerText.replace(/\\s+/g,' ').replace(/^\\S+ /,'').trim()])"); out['levels'] = [t for _, t in sorted(rows)]
            out['chips'] = [' '.join(t.split()) for t in await q.locator('.mlevels button').all_inner_texts()]
            await q.click('.mlevels [data-lv="2"]'); await q.wait_for_timeout(200); out['only'] = await q.locator('.mrow .grow > b').all_inner_texts()
        await b.close()
    check(out['before'] == [1, 1, '7'], 'nothing chosen: everything as before, and an offer to choose', out['before'])
    check(len(out['picker']) == 3 and 'คำเหมือน' in out['picker'][0] and 'ฝึกแล้ว 3/18 คำ' in out['picker'][1] and out['save'] == 'ฝึกที่เลือก (1)', 'the choices, practised lately first', (out['picker'], out['save']))
    check(out['rows'] == 1 and 'Idioms: part w · 2/3' in out['row'] and 'ผ่าน 3/18 คำ' in out['row'] and 'ฝึกต่อ' in out['row'] and 'ถึงรอบ 3 คำ' in out['row'], 'home: where to go on, how far, how many due', out['row'])
    check(out['after'][:4] == [0, 0, '3', '3'] and 'อีก 4 คำ' in out['after'][4], 'due and new words of the chosen group only; the others said below', out['after'])
    check(sorted(out['recent']) == ['Idioms: part u', 'Idioms: part w'] and out['fits'], 'recent scenes of the group; the page fits a phone', (out['recent'], out['fits']))
    check(all('Idioms' in s for s in out['seen']) and len(out['seen']) == 3, 'the review asks only words of the group', out['seen'])
    check('ยังเหลือคำที่ถึงรอบวันนี้อีก 3 คำ' in out['end'] and out['others_n'] == '1/4', 'the end of a round counts the group; the others can be reviewed too', (out['end'], out['others_n']))
    check(out['go'] == ['Idioms: part w', 'quiz'], 'continue goes to the chapter practised last', out['go'])
    check('ชุดนี้ 🟠 กำลังฝึก 33% ผ่าน 2/3 คำ · ★ 0/3' in out['cat'] and 'แม่นแล้ว 0/6 ชุด' in out['cat'] and '🟡 ยังไม่แม่น 66% ผ่านครบแล้ว · เหลือเก็บ ★ อีก 2 คำ' in out['cat2'], 'while practising: the level and % of this set, moving with each word', (out['cat'], out['cat2']))
    check('ประโยคชุดนี้ 0% ได้ ★ 0/2 ประโยค · เหลืออีก 2' in out['s1'] and '50%' in out['s2'] and 'ได้ ★ 1/2 ประโยค' in out['s2'], 'sentence game: ★ sentences of this set, at once', (out['s1'], out['s2']))
    check(out['levels'] == ['จำได้นาน 100%', 'แม่นแล้ว 100%', 'กำลังฝึก 50% 🔁 ถึงรอบ 2 คำ', 'ยังไม่แม่น 66%', 'ยังไม่เริ่ม', 'ยังไม่เริ่ม'], 'the manual: each set with its level, %, words due', out['levels'])
    check(out['chips'] == ['ทั้งหมด 6', '🟡 ยังไม่แม่น 1', '🟠 กำลังฝึก 1', '🟢 แม่นแล้ว 1', '🏯 จำได้นาน 1', '⚪ ยังไม่เริ่ม 2'] and out['only'] == ['Idioms: part x'] and out['dots'] == ['lv4', 'lv3', 'lv1 at', 'lv2', 'lv0', 'lv0'], 'how many at each level, a tap shows only those; one dot for each set', (out['chips'], out['only'], out['dots']))
    check('🟠 กำลังฝึก' in out['cards'], 'cards show the level', out['cards'])
    check(not out['lv_en'], 'English menus: no Thai in the levels', out['lv_en'])
    check('✓' in out['man'][0] and out['man'][1] == ['Idioms: part w', 'Idioms: part u'] and out['man'][2] == 4 and 'part w' in out['man'][3], 'the manual: in progress first', out['man'])
    check(out['off'] == [] and out['all_again'] == [1, '7'], 'taken off: everything again', (out['off'], out['all_again']))
    check(len(out['two'][0]) == 2 and any('My kitchen · 1/2' in t for t in out['two'][0]) and out['two'][1] == '4' and out['kept'] == [2, '4'], 'my own scenes as a group; kept after a reload', (out['two'], out['kept']))
    check(len(out['offline'][0]) == 2 and any('คำเหมือน' in t for t in out['offline'][0]) and out['offline'][1] == '4', 'the same without the library (offline)', out['offline'])
    check(not out['en_left'], 'English menus: no Thai left', out['en_left'])
    finish('🎯 what I am practising', out, errs)
asyncio.run(main())
