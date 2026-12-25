# 🏷 "Show all labels" on a word-card scene (a list made into a picture: equal wide cards, the Thai meaning in the middle):
# each English label sits on its card's top edge, not over the text; in the typing review the ✓ does too.
# A photo scene's labels stay in the middle of their boxes.
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *

CATS = [{'id': 'idioms', 'name_th': 'สำนวน (Idioms)', 'name_en': 'Idioms', 'emoji': '💬', 'sort': 140}]
def cards(gid):
    words = [('break a leg', 'ขอให้โชคดี'), ('in hot water', 'เจอปัญหาใหญ่'), ('on cloud nine', 'มีความสุขสุด ๆ'), ('keep an eye on', 'จับตาดู')]
    items = {f'{gid}i{k}': {'word': w, 'th': th, 'x': 28 + 582 * (k % 2), 'y': 128 + 170 * (k // 2), 'w': 562, 'h': 152} for k, (w, th) in enumerate(words)}
    return {'id': gid, 'title': 'Idioms: cards', 'title_th': '', 'category': 'idioms', 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1',
            'img_ver': 1, 'word_count': 4, 'w': 1200, 'h': 480, 'items': items, 'sentence_count': 0, 'wl': [[w, 'B1'] for w, _ in words]}
def photo(gid):
    items = {f'{gid}i{k}': {'word': w, 'th': th, 'x': x, 'y': y, 'w': bw, 'h': bh} for k, (w, th, x, y, bw, bh) in enumerate(
        [('cup', 'ถ้วย', 60, 300, 120, 100), ('lamp', 'โคมไฟ', 400, 60, 90, 200), ('book', 'หนังสือ', 700, 360, 160, 60), ('chair', 'เก้าอี้', 900, 200, 150, 220)])}
    return {'id': gid, 'title': 'Idioms: photo', 'title_th': '', 'category': 'idioms', 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1',
            'img_ver': 1, 'word_count': 4, 'w': 1200, 'h': 480, 'items': items, 'sentence_count': 0, 'wl': [[i['word'], 'B1'] for i in items.values()]}
SC = {'gc': {**cards('gc'), 'cards': True}, 'gp': photo('gp')}   # the Worker says which are word cards
PIC = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC')

async def extra(r):
    u = r.request.url.split('?')[0]
    if u.endswith('/api/gallery'):
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'categories': CATS, 'scenes': [{k: v for k, v in s.items() if k != 'items'} for s in SC.values()]}))
    for gid, s in SC.items():
        if u.endswith('/api/gallery/' + gid):
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({k: v for k, v in s.items() if k not in ('wl', 'sentence_count')}))
        if u.endswith(f'/g/{gid}.webp') or u.endswith(f'/g/{gid}-t.webp'): return await r.fulfill(status=200, content_type='image/png', body=PIC)
    return False

# each label's centre, relative to its box: 0 = the top edge, 0.5 = the middle
REL = """(()=>{ const out=[]; for(const m of document.querySelectorAll('#overlay .mini, #overlay .badge')){ const r=m.getBoundingClientRect(), cy=(r.top+r.bottom)/2, cx=(r.left+r.right)/2;
  let best=null; for(const b of document.querySelectorAll('#scene .hs .box')){ const q=b.getBoundingClientRect(); if(cx>=q.left-2 && cx<=q.right+2 && cy>=q.top-30 && cy<=q.bottom+2){ best=Math.round((cy-q.top)/(q.bottom-q.top)*100)/100; break; } }
  out.push([m.className, best]); } return out; })()"""

async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        ctx = await b.new_context(locale='th-TH', viewport={'width': 1300, 'height': 900}, service_workers='block', timezone_id='Asia/Bangkok')
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', lambda r: app_route(r, extra=extra)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(2500)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(600); await pg.click('#manualsView .mcard'); await pg.wait_for_timeout(300)
        for k, name in ((0, 'cards'), (1, 'photo')):
            await pg.click(f'#manualsView .mrow >> nth={k} >> button'); await pg.wait_for_timeout(1500)
            await pg.evaluate("[...document.querySelectorAll('button')].find(b=>/ป้ายและกรอบทั้งหมด/.test(b.getAttribute('aria-label')||''))?.click()"); await pg.wait_for_timeout(500)
            out[name] = await pg.evaluate(REL)
            await pg.locator(f'#scene .item[data-id="g{name[0]}i2"]').first.dispatch_event('click'); await pg.wait_for_timeout(300); out['tag_' + name] = await pg.inner_text('#tag')
            if name == 'cards': await pg.screenshot(path=shot('card_tag.png'))
            if name == 'cards': await pg.screenshot(path=shot('card_labels.png'))
            await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(400)
            await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(400)
        # the typing review on the cards: answer one, its ✓ on the top edge
        await pg.click('#manualsView .mrow >> nth=0 >> button'); await pg.wait_for_timeout(1200)
        await pg.locator('#scene .item[data-id="gci0"]').first.dispatch_event('click'); await pg.wait_for_timeout(300)
        await pg.fill('#qin', 'break a leg'); await pg.press('#qin', 'Enter'); await pg.wait_for_timeout(2600)
        out['badge'] = [x for x in await pg.evaluate(REL) if 'badge' in x[0]]
        # home and library: the whole picture, nothing on top of it (a photo keeps its labels and badges)
        await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(500)
        out['home']=await pg.evaluate("[document.querySelector('.cont .cimg svg').getAttribute('preserveAspectRatio'), document.querySelectorAll('.cont .cimg svg g').length]")
        await pg.evaluate("[...document.querySelectorAll('button')].find(b=>/คลังฉาก/.test(b.textContent)).click()"); await pg.wait_for_timeout(1000)
        out['thumbs']=await pg.evaluate('''[...document.querySelectorAll('.lcard .thumb')].filter(t=>/Idioms/.test(t.parentNode.textContent)).map(t=>{ const i=t.querySelector('img'), r=i.getBoundingClientRect();
          return [/cards/.test(t.parentNode.textContent), getComputedStyle(i).objectFit, [...t.children].filter(c=>c!==i).some(c=>c.getBoundingClientRect().bottom>r.top+0.5)]; })''')
        await b.close()
    check(len(out['cards']) == 4 and all(r is not None and abs(r) <= 0.12 for _, r in out['cards']), 'word cards: each label on its card\'s top edge', out['cards'])
    check(len(out['photo']) == 4 and all(r is not None and 0.4 <= r <= 0.6 for _, r in out['photo']), 'a photo scene: labels in the middle of their boxes', out['photo'])
    check('on cloud nine' in out['tag_cards'] and 'มีความสุข' not in out['tag_cards'] and 'book' in out['tag_photo'] and 'หนังสือ' in out['tag_photo'], 'the label of a tapped word: English only on cards (the Thai is on the card), with the meaning on a photo', (out['tag_cards'], out['tag_photo']))
    check(out['home'] == ['xMidYMid meet', 0], 'home: the word cards whole, without labels over them', out['home'])
    check({tuple(t) for t in out['thumbs']} == {(True, 'contain', False), (False, 'cover', True)}, 'library: word cards whole with the badges above, photos as before', out['thumbs'])
    check(len(out['badge']) == 1 and abs(out['badge'][0][1]) <= 0.12, 'word cards: the ✓ on the top edge too', out['badge'])
    finish('labels on word cards', out, errs)
asyncio.run(main())
