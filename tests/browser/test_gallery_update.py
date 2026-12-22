# 🔄 A library scene grows after a learner added it (two chapters made one: same id, more words, a new picture):
# the learner's copy takes the new words and picture when the library loads, and the words it had keep their
# progress (same item ids). It updates once; a copy from before versions were kept, with nothing new, is left alone.
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *

CATS = [{'id': 'phrasal-verbs', 'name_th': 'กริยาวลี (Phrasal Verbs)', 'name_en': 'Phrasal verbs', 'emoji': '🔗', 'sort': 130}]
def scene(gid, ver, words, h=300):
    items = {f'{gid}v{ver}i{k}': {'word': w, 'th': th, 'x': 20 + 200 * (k % 4), 'y': 40 + 130 * (k // 4), 'w': 180, 'h': 120} for k, (w, th) in enumerate(words)}
    return {'id': gid, 'title': 'Phrasal verbs: ' + gid, 'title_th': '', 'category': 'phrasal-verbs', 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1',
            'img_ver': ver, 'word_count': len(words), 'w': 1000, 'h': h, 'items': items, 'sentence_count': 0, 'wl': [[w, 'B1'] for w, _ in words]}
V1 = {'give': scene('give', 1, [('give up', 'ยอมแพ้'), ('give back', 'คืนให้')]), 'put': scene('put', 1, [('put off', 'เลื่อน'), ('put on', 'สวม')])}
V2 = {'give': scene('give', 2, [('give up', 'ยอมแพ้'), ('give back', 'คืนให้'), ('give over', 'หยุดเสียที')], h=440), 'put': V1['put']}
STATE = {'v': V1, 'full': []}
PIC = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC')

async def extra(r):
    u = r.request.url.split('?')[0]; V = STATE['v']
    if u.endswith('/api/gallery'):
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'categories': CATS, 'scenes': [{k: v for k, v in s.items() if k != 'items'} for s in V.values()]}))
    for gid, s in V.items():
        if u.endswith('/api/gallery/' + gid):
            STATE['full'].append(gid)
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({k: v for k, v in s.items() if k not in ('wl', 'sentence_count')}))
        if u.endswith(f'/g/{gid}.webp') or u.endswith(f'/g/{gid}-t.webp'): return await r.fulfill(status=200, content_type='image/png', body=PIC)
    return False

COPY = """(([gid])=>{ const sid=JSON.parse(localStorage.getItem('pv-gal')||'{}')[gid], sc=(JSON.parse(localStorage.getItem('pv-scenes2')||'[]')).find(x=>x.id===sid)||{};
  return { sid, h:sc.h, words:Object.entries(sc.items||{}).map(([id,it])=>id+'='+it.word).sort(), gv:(sc.meta||{}).gv||null,
    prog:(JSON.parse(localStorage.getItem('pv-progress')||'{}')[sid]||{}).done||{}, ver:JSON.parse(localStorage.getItem('pv-galv')||'{}')[sid]||null }; })"""

async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p)
        ctx = await b.new_context(locale='th-TH', viewport={'width': 1200, 'height': 900}, service_workers='block', timezone_id='Asia/Bangkok')
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', lambda r: app_route(r, extra=extra)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(2500)
        # start both chapters from the manual (version 1)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(600); await pg.click('#manualsView .mcard'); await pg.wait_for_timeout(300)
        await pg.click('#manualsView .mrow >> nth=0 >> button'); await pg.wait_for_timeout(1500)
        await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(400)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(400)
        await pg.click('#manualsView .mrow >> nth=1 >> button'); await pg.wait_for_timeout(1500)
        await pg.evaluate("document.querySelector('#homeBtn').click()"); await pg.wait_for_timeout(400)
        # progress on "give up"; the "put" copy looks like one from before versions were kept
        await pg.evaluate("""(()=>{ const gal=JSON.parse(localStorage.getItem('pv-gal')), P=JSON.parse(localStorage.getItem('pv-progress')||'{}');
          P[gal.give]={ done:{ givev1i0:{b:4,d:99999} }, star:{ givev1i0:true }, updatedAt:Date.now() }; localStorage.setItem('pv-progress', JSON.stringify(P));
          const S=JSON.parse(localStorage.getItem('pv-scenes2')); S.forEach(sc=>{ if(sc.id===gal.put) delete sc.meta.gv; }); localStorage.setItem('pv-scenes2', JSON.stringify(S));
          const V=JSON.parse(localStorage.getItem('pv-galv')); delete V[gal.put]; localStorage.setItem('pv-galv', JSON.stringify(V)); })()""")
        out['before'] = await pg.evaluate(COPY, ['give'])
        # the library now has "give" with 3 words and a new picture
        STATE['v'] = V2; STATE['full'] = []
        await pg.reload()
        toast = ''
        for _ in range(60):                                                    # until the copy is updated (slow machines too)
            await pg.wait_for_timeout(250)
            t = await pg.evaluate("(document.querySelector('#toast')||{}).innerText||''")
            if 'อัปเดตฉากจากคลังภาพ' in t: toast = t
            if toast and (await pg.evaluate(COPY, ['give']))['ver'] == 2: break
        await pg.wait_for_timeout(500)
        out['after'] = await pg.evaluate(COPY, ['give'])
        out['put'] = await pg.evaluate(COPY, ['put'])
        out['fetched'] = sorted(STATE['full'])
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(600)
        out['card'] = await pg.inner_text('#manualsView .mcard')
        # once only
        STATE['full'] = []; await pg.reload(); await pg.wait_for_timeout(2500)
        out['again'] = STATE['full']
        out['toast'] = toast
        await b.close()
    a, bf = out['after'], out['before']
    check(bf['words'] == ['givev1i0=give up', 'givev1i1=give back'] and bf['gv'] == 1 and bf['ver'] == 1, 'a new copy remembers its library version', bf)
    check(a['words'] == ['givev1i0=give up', 'givev1i1=give back', 'givev2i2=give over'] and a['h'] == 440 and a['gv'] == 2 and a['ver'] == 2,
          'the copy takes the new words and picture; the old words keep their ids', a)
    check(a['prog'].get('givev1i0', {}).get('b') == 4, 'progress on the old words stays', a['prog'])
    check('อัปเดตฉากจากคลังภาพแล้ว 1 ฉาก' in out['toast'], 'the learner is told', out['toast'])
    check(out['fetched'] == ['give'] and out['put']['ver'] == 1 and out['put']['gv'] is None, 'an old copy with nothing new is left alone', (out['fetched'], out['put']))
    check('5 คำ' in out['card'] or '/5' in out['card'], 'the manual counts the new word', out['card'])
    check(out['again'] == [], 'it updates once', out['again'])
    finish('library scene updated in place → the copy follows, progress kept', out, errs)
asyncio.run(main())
