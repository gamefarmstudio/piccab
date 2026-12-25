# 🧩 Synonym cards ("happy = ?"): the learner types a word that means the same. Any of the synonyms is right (★ too), the
# answer shows them all, typing the word on the card is not a miss, and pointing at a card shows the other synonyms.
# An ordinary word beside them is not touched. Antonym cards ("generous ↔ ?") work the same way, asking for the opposite,
# and suffix cards ("happy → ?") ask for the word with an ending.
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *

CATS = [{'id': 'synonyms', 'name_th': 'คำเหมือน (Synonyms)', 'name_en': 'Synonyms', 'emoji': '🧩', 'sort': 155}]
WORDS = [('joyful', 'happy = มีความสุข', ['cheerful', 'delighted']), ('large', 'big = ใหญ่', ['huge', 'massive']), ('silent', 'quiet = เงียบ', []), ('teapot', 'กาน้ำชา', ['tea pot']),
         ('selfish', 'generous ↔ เห็นแก่ตัว', ['mean', 'stingy']), ('cold', 'hot ↔ เย็น', []), ('advisor', 'advise → ที่ปรึกษา', ['adviser'])]
ITEMS = {f'syi{k}': {'word': w, 'th': th, 'alts': al, 'x': 28 + 582 * (k % 2), 'y': 128 + 170 * (k // 2), 'w': 562, 'h': 152} for k, (w, th, al) in enumerate(WORDS)}
SC = {'id': 'sy', 'title': 'Synonyms: test', 'title_th': '', 'category': 'synonyms', 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1',
      'img_ver': 1, 'word_count': 7, 'w': 1200, 'h': 820, 'items': ITEMS}
PIC = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC')

async def extra(r):
    u = r.request.url.split('?')[0]
    if u.endswith('/api/gallery'):
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'categories': CATS, 'scenes': [{**{k: v for k, v in SC.items() if k != 'items'}, 'wl': [[w, 'B1'] for w, _, _ in WORDS], 'sentence_count': 0}]}))
    if u.endswith('/api/gallery/sy'): return await r.fulfill(status=200, content_type='application/json', body=json.dumps(SC))
    if u.endswith('/g/sy.webp') or u.endswith('/g/sy-t.webp'): return await r.fulfill(status=200, content_type='image/png', body=PIC)
    return False

async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        ctx = await b.new_context(locale='th-TH', viewport={'width': 1300, 'height': 900}, service_workers='block', timezone_id='Asia/Bangkok')
        await ctx.add_init_script("window.speechSynthesis && (window.speechSynthesis.speak=()=>{});")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', lambda r: app_route(r, extra=extra)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(2500)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(600); await pg.click('#manualsView .mcard'); await pg.wait_for_timeout(300)
        await pg.click('#manualsView .mrow >> nth=0 >> button'); await pg.wait_for_timeout(1500)
        async def tap(i): await pg.locator(f'#scene .item[data-id="syi{i}"]').first.dispatch_event('click'); await pg.wait_for_timeout(350)
        await tap(0); out['tag'] = await pg.inner_text('#tag')
        await tap(3); out['tag_plain'] = await pg.inner_text('#tag')
        await pg.click('#modes button[data-mode=quiz]'); await pg.wait_for_timeout(600)
        async def type_(v): await pg.fill('#qin', v); await pg.press('#qin', 'Enter'); await pg.wait_for_timeout(300); return await pg.inner_text('#qmsg')
        await tap(0); out['q'] = await pg.inner_text('#qclue')
        await pg.screenshot(path=shot('synonyms_quiz.png'))
        out['head'] = await type_('Happy')                                  # the word on the card: a hint, not a miss
        out['alt'] = await type_('cheerful'); await pg.wait_for_timeout(2700)
        await tap(1); out['wrong'] = await type_('tiny'); out['right'] = await type_('large'); await pg.wait_for_timeout(2700)
        await tap(3); out['plain_clue'] = await pg.is_hidden('#qclue'); out['plain'] = await type_('teapot'); await pg.wait_for_timeout(1500)
        await tap(4); out['aq'] = await pg.inner_text('#qclue'); out['ahead'] = await type_('generous'); out['aok'] = await type_('mean'); await pg.wait_for_timeout(2700)
        await tap(6); out['sq'] = await pg.inner_text('#qclue'); out['shead'] = await type_('advise'); out['sok'] = await type_('adviser'); await pg.wait_for_timeout(2700)
        out['star'] = await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('pv-progress'))).map(p=>Object.keys(p.star||{}).sort())")
        await b.close()
    check('joyful' in out['tag'] and 'also: cheerful, delighted' in out['tag'] and not any('\u0e00' <= c <= '\u0e7f' for c in out['tag']), 'the label: the word and the other synonyms, in English only (the card has the meaning)', out['tag'])
    check('คำเหมือน' not in out['tag_plain'] and out['plain_clue'] and 'teapot' in out['plain'] and '=' not in out['plain'], 'an ordinary word is as before', (out['tag_plain'], out['plain_clue'], out['plain']))
    check('happy = ?' in out['q'] and 'joyful' not in out['q'] and 'cheerful' not in out['q'], 'the question says which word, and gives nothing away', out['q'])
    check('คำที่โจทย์ให้มา' in out['head'], 'typing the word on the card: told to type another', out['head'])
    check('★' in out['alt'] and 'happy = joyful, cheerful, delighted' in out['alt'], 'any synonym is right, with ★, and all are shown', out['alt'])
    check('ยังไม่ใช่' in out['wrong'] and '✓' in out['right'] and '★' not in out['right'].split('·')[0], 'a wrong word is still a miss', (out['wrong'], out['right']))
    check(any(s == ['syi0', 'syi3', 'syi4', 'syi6'] for s in out['star']), 'stars kept', out['star'])
    check('generous ↔ ?' in out['aq'] and 'ตรงข้าม' in out['aq'] and 'ตรงข้าม' in out['ahead'] and '★' in out['aok'] and 'generous ↔ selfish, mean, stingy' in out['aok'], 'an antonym card asks for the opposite', (out['aq'], out['ahead'], out['aok']))
    check('advise → ?' in out['sq'] and 'คำลงท้าย' in out['sq'] and 'advisor' not in out['sq'] and 'เติมคำลงท้าย' in out['shead'] and '★' in out['sok'] and 'advise → advisor, adviser' in out['sok'], 'a suffix card asks for the word with an ending', (out['sq'], out['shead'], out['sok']))
    finish('synonym cards', out, errs)
asyncio.run(main())
