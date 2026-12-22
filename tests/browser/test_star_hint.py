# ★ is for typing a word right with no help. The learner is told: the first time help (💡 / 🔊 / answer) is used on a
# word without ★, a note says it will get ✓ but not ★; the right answer after help says how to get ★ next time; and
# when every word has ✓ but some lack ★, the bar says what to do. Reopening the scene and typing it cleanly gives ★.
import asyncio, re
from playwright.async_api import async_playwright
from common import *
CORE=(ROOT/'app'/'js'/'core.js').read_text(encoding='utf-8')
WORD=dict(re.findall(r"^\s+'([a-z0-9-]+)':\s*\{word:'([^']+)'", CORE, re.M))
async def answer(pg, i, help=None):
    await pg.locator(f'#scene .item[data-id="{i}"]').first.dispatch_event('click'); await pg.wait_for_timeout(300)
    if help: await pg.click(help); await pg.wait_for_timeout(200)
    await pg.fill('#qin', WORD[i]); await pg.press('#qin','Enter'); await pg.wait_for_timeout(250)
    return await pg.inner_text('#qmsg')
async def main():
    out={}; errs=[]
    async with async_playwright() as p:
        b=await launch(p)
        ctx=await b.new_context(locale='th-TH', viewport={'width':1100,'height':860}, service_workers='block')
        await ctx.add_init_script("window.speechSynthesis && (window.speechSynthesis.speak=()=>{});")
        pg=await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', lambda r: app_route(r)); await pg.goto('https://piccab.test/app'); await pg.wait_for_timeout(700)
        await pg.click('.cont .icbtn'); await pg.wait_for_timeout(200); await pg.click('.mopt[data-mode=quiz]'); await pg.wait_for_timeout(600)
        ids=[i for i in await pg.evaluate("[...document.querySelectorAll('#scene .item[data-id]')].map(e=>e.dataset.id)") if i in WORD]
        out['n']=len(ids)
        # the first word with 🔊: a note, ✓ but no ★, and how to get it
        await pg.locator(f'#scene .item[data-id="{ids[0]}"]').first.dispatch_event('click'); await pg.wait_for_timeout(300)
        await pg.click('#qsay'); await pg.wait_for_timeout(200)
        out['note']=await pg.inner_text('#toast')
        await pg.fill('#qin', WORD[ids[0]]); await pg.press('#qin','Enter'); await pg.wait_for_timeout(250)
        out['msg_help']=await pg.inner_text('#qmsg'); await pg.wait_for_timeout(2600)
        # the rest cleanly: ★ and no tip
        out['msg_clean']=await answer(pg, ids[1]); await pg.wait_for_timeout(1300)
        for i in ids[2:]: await answer(pg, i); await pg.wait_for_timeout(1300)
        await pg.evaluate("document.querySelectorAll('.roundend .x, #roundEnd .x, .mbox .x').forEach(b=>b.click())"); await pg.wait_for_timeout(400)
        out['bar']=await pg.inner_text('#sub')
        # back in, cleanly: ★
        await pg.reload(); await pg.wait_for_timeout(900)
        await pg.click('.cont button:has-text("ฝึกต่อ")'); await pg.wait_for_timeout(600)          # the last mode: ⌨️ ทบทวน
        out['mode']=await pg.evaluate("document.querySelector('#modes button.on').dataset.mode")
        out['msg_again']=await answer(pg, ids[0]); await pg.wait_for_timeout(1300)
        out['bar2']=await pg.inner_text('#sub')
        out['count']=await pg.evaluate("localStorage.getItem('pv-starhint')")
        await b.close()
    check('จะได้ ✓ แต่ยังไม่ได้ ★' in out['note'], 'help on a word without ★: a note says what it costs', out['note'])
    check(out['msg_help'].startswith('ถูกต้อง! ✓') and 'จะได้ ★' in out['msg_help'] and 'ถูกต้อง! เก่งมาก ★' in out['msg_clean'] and 'จะได้ ★' not in out['msg_clean'],
          'after help: ✓ and how to get ★; a clean answer: ★, no tip', (out['msg_help'], out['msg_clean']))
    check('ยังไม่มี ★ 1 คำ' in out['bar'], 'every word ✓, one without ★: the bar says what to do', out['bar'])
    check(out['mode']=='quiz' and 'เก่งมาก ★' in out['msg_again'] and 'ได้ ★ ครบทุกคำแล้ว' in out['bar2'] and out['count']=='1', 'opened again and typed cleanly: ★ on every word', (out['msg_again'], out['bar2'], out['count']))
    finish('how to earn ★', out, errs)
asyncio.run(main())
