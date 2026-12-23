# 🧬 Library scenes that were in twice become one (g.was = the hidden ones): a learner's copy of a hidden scene becomes the
# copy of the scene that stayed, with its ✓ ★ and reviews; with copies of both, what was passed in one counts in the other,
# in every language; no scene of the learner's is removed. A copy added on another device (meta.gal only) is found too.
import asyncio, base64, json
from playwright.async_api import async_playwright
from common import *

CATS = [{'id': 'phrasal-verbs', 'name_th': 'กริยาวลี (Phrasal Verbs)', 'name_en': 'Phrasal verbs', 'emoji': '🔗', 'sort': 130}]
def scene(gid, name, words, **k):
    items = {f'{gid}i{n}': {'word': w, 'th': 'ก', 'x': 20 + 200 * n, 'y': 40, 'w': 180, 'h': 120} for n, w in enumerate(words)}
    return {'id': gid, 'title': 'Phrasal verbs: ' + name, 'title_th': '', 'category': 'phrasal-verbs', 'level': 'intermediate', 'stage': 'm13', 'cefr': 'B1',
            'img_ver': 1, 'word_count': len(words), 'w': 1000, 'h': 300, 'items': items, 'sentence_count': 0, 'wl': [[w, 'B1'] for w in words], **k}
LIB = [scene('lookkeep', 'look', ['look up', 'look for', 'look out'], was=['lookold1']), scene('makekeep', 'make', ['make up', 'make out'], was=['makeold1', 'makeold2']),
       scene('giveonly', 'give', ['give up', 'give in']),
       scene('getkeep1', 'get', ['get up', 'get by', 'get off', 'get in'], was=['getold01', 'getold02'])]
OLD = {g['id']: g for g in (scene('lookold1', 'look', ['look up', 'look for']), scene('makeold1', 'make', ['make up', 'make out']),
                          scene('getold01', 'get', ['get up', 'get by']), scene('getold02', 'get 2', ['get off', 'get in']))}   # two chapters made one
PIC = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAGQAAAAeCAIAAABVOSykAAAARUlEQVR42u3QoQ0AAAgDsP3/KhqD4gU0adILmuniKApkyZIlS5YsBbJkyZIlS5YCWbJkyZIlS4EsWbJkyZKlQJYsWbJ+WvuPbKA+kn0JAAAAAElFTkSuQmCC')
async def extra(r):
    u = r.request.url.split('?')[0]
    if u.endswith('/api/gallery'):
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'categories': CATS, 'scenes': [{k: v for k, v in s.items() if k != 'items'} for s in LIB]}))
    for s in LIB:
        if u.endswith('/api/gallery/' + s['id']): return await r.fulfill(status=200, content_type='application/json', body=json.dumps({k: v for k, v in s.items() if k not in ('wl', 'was')}))
        if u.endswith(f"/g/{s['id']}.webp") or u.endswith(f"/g/{s['id']}-t.webp"): return await r.fulfill(status=200, content_type='image/png', body=PIC)
    return False
def copy(sid, g): return {'id': sid, 'name': g['title'], 'w': 1000, 'h': 300, 'items': g['items'], 'img': 'data:image/png;base64,' + base64.b64encode(PIC).decode(), 'updatedAt': 1, 'meta': {'gal': g['id'], 'gv': 1}}
SCENES = [copy('sLook', OLD['lookold1']), copy('sMakeOld', OLD['makeold1']), copy('sMake', LIB[1]), copy('sGive', LIB[2]), copy('sGet', OLD['getold01']), copy('sGet2', OLD['getold02'])]
PROG = {'sLook': {'done': {'lookold1i0': {'b': 4, 'd': 99999}}, 'star': {'lookold1i0': True}, 'updatedAt': 1},
        'sMakeOld': {'done': {'makeold1i0': {'b': 3, 'd': 99999}, 'makeold1i1@de': {'b': 2, 'd': 99999}}, 'star': {'makeold1i0': True}, 'updatedAt': 1},
        'sMake': {'done': {'makekeepi0': {'b': 1, 'd': 99999}, 'makekeepi1': {'b': 5, 'd': 99999}}, 'star': {}, 'updatedAt': 1},
        'sGet': {'done': {'getold01i0': {'b': 2, 'd': 99999}}, 'star': {}, 'updatedAt': 1}, 'sGet2': {'done': {'getold02i0': {'b': 4, 'd': 99999}}, 'star': {'getold02i0': True}, 'updatedAt': 1},
        'sGive': {'done': {'giveonlyi0': {'b': 1, 'd': 99999}}, 'star': {}, 'updatedAt': 1}}
STATE = """(()=>{ const g=k=>JSON.parse(localStorage.getItem(k)||'null'), S=g('pv-scenes2')||[], P=g('pv-progress')||{};
  return { gal:g('pv-gal'), scenes:S.map(s=>[s.id,(s.meta||{}).gal,Object.entries(s.items).map(([k,i])=>k+'='+i.word).join()]), prog:Object.fromEntries(Object.entries(P).map(([k,p])=>[k,{done:p.done,star:p.star}])) }; })()"""
async def main():
    out = {}; errs = []
    async with async_playwright() as p:
        b = await launch(p); ctx = await b.new_context(locale='th-TH', viewport={'width': 1200, 'height': 900}, service_workers='block', timezone_id='Asia/Bangkok')
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.add_init_script("if(!localStorage.getItem('t-set')){ localStorage.setItem('t-set','1'); for(const [k,v] of Object.entries(%s)) localStorage.setItem(k, JSON.stringify(v)); }" % json.dumps(
            {'pv-scenes2': SCENES, 'pv-progress': PROG, 'pv-gal': {'lookold1': 'sLook', 'makeold1': 'sMakeOld', 'makekeep': 'sMake', 'getold01': 'sGet', 'getold02': 'sGet2'}, 'pv-galv': {'sGet': 1, 'sGet2': 1, 'sLook': 1, 'sMakeOld': 1, 'sMake': 1, 'sGive': 1}}))
        await pg.route('**/*', lambda r: app_route(r, extra=extra)); await pg.goto('https://piccab.test/app')
        for _ in range(60):
            await pg.wait_for_timeout(250)
            if 'look out' in (j := json.dumps(await pg.evaluate(STATE))) and 'getold02' not in json.dumps(json.loads(j)['gal']): break
        await pg.wait_for_timeout(600); out['s'] = await pg.evaluate(STATE)
        await pg.click('.hubs .tile.mtile'); await pg.wait_for_timeout(500); await pg.click('#manualsView .mcard'); await pg.wait_for_timeout(500)
        out['rows'] = [' '.join(t.split()) for t in await pg.locator('#manualsView .mrow').all_inner_texts()]
        await pg.reload(); await pg.wait_for_timeout(2500); out['again'] = await pg.evaluate(STATE) == out['s']
        await b.close()
    s = out['s']; sc = {x[0]: x[1:] for x in s['scenes']}; P = s['prog']
    check(s['gal'] == {'makekeep': 'sMake', 'lookkeep': 'sLook', 'getkeep1': 'sGet'} and len(sc) == 6 and all(sc[k][0] == v for k, v in {'sLook': 'lookkeep', 'sMakeOld': 'makekeep', 'sMake': 'makekeep', 'sGive': 'giveonly'}.items()), 'copies point to the scene that stayed, none removed', s)
    check(sc['sLook'][1].startswith('lookold1i0=look up,lookold1i1=look for') and 'look out' in sc['sLook'][1] and P['sLook']['done']['lookold1i0']['b'] == 4 and P['sLook']['star'] == {'lookold1i0': True}, 'the copy takes the missing word and keeps its progress', (sc['sLook'], P['sLook']))
    check(P['sMake']['done'] == {'makekeepi0': {'b': 3, 'd': 99999}, 'makekeepi1': {'b': 5, 'd': 99999}, 'makekeepi1@de': {'b': 2, 'd': 99999}} and P['sMake']['star'] == {'makekeepi0': True}, 'copies of both: the further step of each word counts', P['sMake'])
    byw = {w.split('=')[1]: w.split('=')[0] for w in sc['sGet'][1].split(',')}
    check(set(byw) == {'get up', 'get by', 'get off', 'get in'} and P['sGet']['done'].get(byw['get up'], {}).get('b') == 2 and P['sGet']['done'].get(byw['get off'], {}).get('b') == 4 and P['sGet']['star'] == {byw['get off']: True}, 'two chapters made one: the progress of both is in it', (sc['sGet'], P['sGet']))
    check(len(out['rows']) == 4 and not any('ยังไม่เริ่ม' in r for r in out['rows']), 'the manual shows all four as started (give: added on another device)', out['rows'])
    check(out['again'], 'it happens once')
    finish('repeated library scenes made one → copies and progress follow', out, errs)
asyncio.run(main())
