"""Picture library from a word list (tools/list-scenes/make.py): word cards with the Thai meaning, no photo.
The admin imports the first 10 Phrasal Verbs scenes (picture + JSON) in one go: right category, words on their cards,
the example sentences linked to the phrasal verb (gave up → give up), and the edges kept ("crop": false).
Then the full 130 list: 6 chapters grow ("replace": true updates the scene in place, same id) and 8 are new."""
import asyncio, glob, json, os, subprocess, sys, tempfile, urllib.request
from playwright.async_api import async_playwright
from common import *
BASE=SERVER
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
async def fwd(r):
    resp=await r.fetch(url=r.request.url.replace('https://oftzpfyydnmahkntucnj.supabase.co', FAKE)); await r.fulfill(response=resp)
async def login(pg, em):
    await pg.click('#acctBtn'); await pg.fill('.mbox input[type=email]',em); await pg.click('.mbox button.primary'); await pg.wait_for_timeout(400)
    await pg.type('.mbox input.code','123456'); await pg.press('.mbox input.code','Enter'); await pg.wait_for_timeout(2500)
def fake(path, body=None):
    rq=urllib.request.Request(FAKE+path, data=json.dumps(body).encode() if body is not None else None, method='POST' if body is not None else 'GET',
        headers={'apikey':'sb_secret_test','authorization':'Bearer sb_secret_test','content-type':'application/json'})
    with urllib.request.urlopen(rq) as x: return json.loads(x.read() or b'null')
async def main():
    out={}; errs=[]
    # the first version: 10 chapters, the 6 that grew later with only their first words
    full=json.load(open(os.path.join(ROOT,'tools/list-scenes/phrasal-verbs.json')))
    FIRST={'GIVE':6, 'LOOK':6, 'GET':6, 'TURN':5, 'TAKE':5, 'BREAK':5}
    v1={**full, 'groups':[{k:v for k,v in g.items() if k!='replace'} | {'words':g['words'][:FIRST.get(g['verb'], 99)]} for g in full['groups'][:10]]}
    d=tempfile.mkdtemp(); v1p=os.path.join(d,'v1.json'); json.dump(v1, open(v1p,'w'), ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), v1p, d], check=True, capture_output=True)
    files=sorted(glob.glob(d+'/*.jpg')+[f for f in glob.glob(d+'/*.json') if not f.endswith('v1.json')]); out['files']=len(files)
    # the full list: only the chapters that changed or are new
    CHANGED=['give','look','get','turn','take','break','make','come','let','move','go 1','go 2','fall','more']
    d5=tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/phrasal-verbs.json'), d5, *CHANGED], check=True, capture_output=True)
    files2=sorted(glob.glob(d5+'/*.jpg')+glob.glob(d5+'/*.json'))
    fake('/rest/v1/gallery_categories', {'id':'phrasal-verbs','name_th':'กริยาวลี (Phrasal Verbs)','name_en':'Phrasal verbs','emoji':'🔗','sort':130})   # supabase/2026-11-gallery-phrasal.sql
    async with async_playwright() as p:
        b=await launch(p)
        ctx=await b.new_context(locale='th-TH', viewport={'width':1200,'height':900}, service_workers='block')
        A=await ctx.new_page(); A.on('pageerror', lambda e: errs.append(str(e))); await A.route('https://oftzpfyydnmahkntucnj.supabase.co/**', fwd)
        await A.goto(BASE+'/app'); await A.wait_for_timeout(500); await login(A,'boss@piccab.th')
        await A.click('#acctBtn'); await A.wait_for_timeout(300); await A.click('#mbox button:has-text("ดูแลระบบ")'); await A.wait_for_timeout(1000)
        await A.click('.admtabs button:has-text("คลังภาพ")'); await A.wait_for_timeout(1200)
        out['crop_on']=await A.is_checked('.galcrop')                                   # the default for Gemini pictures stays on
        await A.set_input_files('.galfiles', files); await A.wait_for_selector('#mbox h3:has-text("นำเข้าคลังภาพ")', timeout=90000)
        out['result']=await A.inner_text('#mbox'); await A.click('#mbox button.primary'); await A.wait_for_timeout(1500)
        gs=fake('/rest/v1/gallery_scenes')
        # tick all the drafts but one and publish them together
        out['ticks']=[await A.locator('.galtick').count(), await A.is_disabled('.galgo')]
        await A.check('.galall'); out['go_all']=await A.inner_text('.galgo')
        keep=await A.locator('.galtick').first.get_attribute('data-id'); await A.locator('.galtick').first.uncheck()
        out['go_some']=await A.inner_text('.galgo'); out['half']=await A.evaluate("document.querySelector('.galall').indeterminate")
        await A.locator('.galpick').scroll_into_view_if_needed(); await A.screenshot(path=shot('gal_pick.png'))
        await A.click('.galgo')
        for _ in range(120):
            await A.wait_for_timeout(500)
            if await A.locator('.galtick').count()==1: break
        out['left']=[g['id'] for g in fake('/rest/v1/gallery_scenes') if not g['published']]==[keep]
        # the next import publishes straight away
        out['pub_off']=not await A.is_checked('.galpub'); await A.check('.galpub')
        await A.locator('.galimp').scroll_into_view_if_needed(); await A.screenshot(path=shot('gal_import.png'))
        await A.set_input_files('.galfiles', files2); await A.wait_for_selector('#mbox h3:has-text("นำเข้าคลังภาพ")', timeout=180000)
        out['result2']=await A.inner_text('#mbox'); await A.click('#mbox button.primary'); await A.wait_for_timeout(1500)
        snap=fake('/rest/v1/gallery_scenes')
        # the same files again (also a chapter without "replace"): updated, not added twice; other words under a taken name: a draft
        again=files2[:]+[f for f in files if f.rsplit('.',1)[0].endswith(('-cut','-give'))]
        again=[f for f in again if f in files or f.rsplit('.',1)[0].endswith(('-make','-look'))]
        await A.set_input_files('.galfiles', again); await A.wait_for_selector('#mbox h3:has-text("นำเข้าคลังภาพ")', timeout=180000)
        out['result3']=await A.inner_text('#mbox'); await A.click('#mbox button.primary'); await A.wait_for_timeout(1500)
        third=fake('/rest/v1/gallery_scenes'); new3=[g for g in third if g['id'] not in {x['id'] for x in snap}]
        out['again']=(len(third)-len(snap), [(g['title'], g['word_count'], g['published']) for g in new3])
        # scenes that are in twice (an older app added them): one button makes them one; the repeats are hidden, not deleted
        look=[g for g in third if g['title']=='Phrasal verbs: look'][0]; make=[g for g in third if g['title']=='Phrasal verbs: make'][0]
        few=dict(list(look['items'].items())[:6])
        for i,(g,its) in enumerate(((look,look['items']),(look,few),(make,make['items']))):
            fake('/rest/v1/gallery_scenes', {**g,'id':f'dup{i}aaaaaa','items':its,'word_count':len(its),'published':True,'created_at':f'z{i}'})
        fake('/rest/v1/gallery_scenes', {**look,'id':'dup3aaaaaa','title':'Phrasal verbs: look 2','items':dict(list(look['items'].items())[6:]),'word_count':5,'published':True,'created_at':'z3'})   # chapters made one
        await A.click('#adminView button[title="โหลดใหม่"]'); await A.wait_for_selector('.galtwins', timeout=20000)
        out['twins']=await A.inner_text('.galtwins'); await A.locator('.galtwins').scroll_into_view_if_needed(); await A.screenshot(path=shot('gal_twins.png'))
        await A.click('.galmerge')
        for _ in range(60):
            await A.wait_for_timeout(500)
            if not await A.locator('.galtwins').count(): break
        await A.click('.galst button:has-text("ซ้ำ ซ่อนไว้")'); await A.wait_for_timeout(400)
        out['hid_view']=[await A.locator('.galrow').count(), await A.locator('.galtick').count()]; await A.screenshot(path=shot('gal_twins_hidden.png'))
        out['merged']=sorted((g['id'][:4] if g['id'].startswith('dup') else 'kept', g['published']) for g in fake('/rest/v1/gallery_scenes') if g['title'] in ('Phrasal verbs: look','Phrasal verbs: look 2','Phrasal verbs: make'))
        out['go']=[g['published'] for g in fake('/rest/v1/gallery_scenes') if g['title'] in ('Phrasal verbs: go 1','Phrasal verbs: go 2')]
        out['was']=await A.evaluate("fetch('/api/gallery?x=1').then(r=>r.json()).then(j=>Object.fromEntries(j.scenes.filter(g=>g.was).map(g=>[g.title, g.was.filter(x=>x.startsWith('dup')).length])))")
        # 🧹 the hidden repeats deleted for good (asks first): nothing else goes, and the app is still told what they became
        n0=len(fake('/rest/v1/gallery_scenes')); live0=sum(g['published'] for g in fake('/rest/v1/gallery_scenes'))
        out['server']=await A.evaluate("""(async()=>{ const k=Object.keys(localStorage).find(k=>/auth-token/.test(k)), t=k && JSON.parse(localStorage.getItem(k)).access_token;
          const live=(await (await fetch('/api/gallery?x=2')).json()).scenes.map(g=>g.id), r=await fetch('/api/admin/gallery/twins/clear',{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+t},body:JSON.stringify({ids:live})});
          return [r.status, await r.json(), (await fetch('/api/admin/gallery/twins/clear',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({ids:live})})).status]; })()""")
        await A.click('.galclear'); await A.wait_for_selector('#mbox .primary'); out['ask']=await A.inner_text('#mbox'); await A.click('#mbox button:has-text("ยกเลิก")'); await A.wait_for_timeout(300); kept=len(fake('/rest/v1/gallery_scenes'))
        await A.click('.galclear'); await A.click('#mbox .primary'); await A.wait_for_timeout(2500); now=fake('/rest/v1/gallery_scenes')
        out['cleared']=[n0-kept, n0-len(now), [g['id'] for g in now if g['id'].startswith('dup')], sum(g['published'] for g in now)==live0, await A.locator('.galst button:has-text("ซ้ำ ซ่อนไว้")').count()]
        out['was2']=await A.evaluate("fetch('/api/gallery?x=3').then(r=>r.json()).then(j=>Object.fromEntries(j.scenes.filter(g=>g.was).map(g=>[g.title, g.was.filter(x=>x.startsWith('dup')).length])))")
        # 🔑 Core 500: 28 scenes at once, 14 cards and all 14 sentences each
        fake('/rest/v1/gallery_categories', {'id':'core-500','name_th':'ศัพท์สอบพื้นฐาน (Core 500)','name_en':'Core 500','emoji':'🔑','sort':158})   # supabase/2026-12-gallery-core-500.sql
        d9=tempfile.mkdtemp(); await asyncio.to_thread(subprocess.run, [sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/core-500.json'), d9], check=True, capture_output=True)
        await A.click('#adminView button[title="โหลดใหม่"]'); await A.wait_for_timeout(1500); await A.check('.galpub')
        await A.set_input_files('.galfiles', sorted(glob.glob(d9+'/*'))); await A.wait_for_selector('#mbox h3:has-text("นำเข้าคลังภาพ")', timeout=240000)
        out['result9']=(await A.inner_text('#mbox'))[-300:]; await A.click('#mbox button.primary')
        core=[g for g in fake('/rest/v1/gallery_scenes') if g['category']=='core-500']
        # 🐝 group words: "a ? of cows" on the card, the whole phrase asked for
        fake('/rest/v1/gallery_categories', {'id':'collective-nouns','name_th':'คำเรียกกลุ่ม (Collective Nouns)','name_en':'Collective nouns','emoji':'🐝','sort':159})   # supabase/2027-01-gallery-collective-nouns.sql
        d10=tempfile.mkdtemp(); await asyncio.to_thread(subprocess.run, [sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/collective-nouns.json'), d10], check=True, capture_output=True)
        await A.wait_for_timeout(1500); await A.check('.galpub'); await A.set_input_files('.galfiles', sorted(glob.glob(d10+'/*'))); await A.wait_for_selector('#mbox h3:has-text("นำเข้าคลังภาพ")', timeout=120000)
        out['result10']=(await A.inner_text('#mbox'))[-300:]; await A.click('#mbox button.primary'); await A.wait_for_timeout(1500)
        grp=[g for g in fake('/rest/v1/gallery_scenes') if g['category']=='collective-nouns']; ride=[i for g in grp for i in g['items'].values() if i['word']=='a peloton of cyclists']
        out['group']=[len(grp), sorted({(g['word_count'], len(g['sentences']), g['published']) for g in grp}), ride and [ride[0]['th'], ride[0]['alts']]]
        rid=next((k for g in grp for k,i in g['items'].items() if i['word']=='a peloton of cyclists'), '')
        # a learner types only the missing word: right
        await A.evaluate("document.querySelector('#homeBtn').click()"); await A.wait_for_timeout(800); await A.click('.hubs .tile.mtile'); await A.wait_for_timeout(1500)
        await A.click('#manualsView .mcard:has-text("คำเรียกกลุ่ม")'); await A.wait_for_timeout(500); await A.click('#manualsView .mrow:has-text("people") button'); await A.wait_for_timeout(2500)
        await A.click('#modes button[data-mode=quiz]'); await A.wait_for_timeout(500); await A.locator(f'#scene .item[data-id="{rid}"]').first.dispatch_event('click'); await A.wait_for_timeout(500)
        await A.screenshot(path=shot('group_words.png')); await A.fill('#qin','peloton'); await A.press('#qin','Enter'); await A.wait_for_timeout(400); out['group_ok']=await A.inner_text('#qmsg')
        out['core']=(len(core), sorted({(g['word_count'], len(g['sentences']), g['published'], g['stage'], g['cefr']) for g in core}))
        await b.close()
    src=v1
    names={json.load(open(f))['title'] for f in files2 if f.endswith('.json')}
    after=snap; out['drafts_after']=sorted(g['title'] for g in after if not g['published'])
    keep_title=[g['title'] for g in after if g['id']==keep][0]
    check(out['ticks']==[10, True] and out['go_all']=='เผยแพร่ที่เลือก (10)' and out['go_some']=='เผยแพร่ที่เลือก (9)' and out['half'], 'drafts: choose all, take one off', (out['ticks'], out['go_all'], out['go_some'], out['half']))
    check(out['left'], 'the chosen drafts are published, the other stays a draft')
    check(out['pub_off'] and out['drafts_after']==([] if keep_title in names else [keep_title]), 'import with "publish straight away" ticked: no new drafts', (out['pub_off'], out['drafts_after']))
    check('เผยแพร่แล้ว' in out['result2'] and 'ยังเป็นฉบับร่าง' not in out['result2'], 'the import result says they are published', out['result2'][-300:])
    gs2=snap
    check(out['again']==(1, [('Phrasal verbs: give', 6, False)]) and out['result3'].count('อัปเดตฉากเดิม')==3 and 'มีฉากชื่อนี้อยู่แล้ว' in out['result3'], 'importing again adds nothing twice; other words under a taken name stay a draft', (out['again'], out['result3']))
    check('มีฉากซ้ำ 4 ฉาก' in out['twins'] and 'look + Phrasal verbs: look 2 · มี 4 ฉาก เก็บฉากที่มี 11 คำ' in out['twins'], 'the repeats are listed first', out['twins'])
    check(out['merged']==[('dup0',False),('dup1',False),('dup2',False),('dup3',False),('kept',True),('kept',True)], 'one of each name stays published, nothing is deleted', out['merged'])
    check(out['go']==[True,True], 'go 1 and go 2 hold different words: both stay', out['go'])
    check(out['hid_view'][0]>=3 and out['hid_view'][1]==0, 'hidden repeats have their own list and no tick to publish them again', out['hid_view'])
    check(out['was'].get('Phrasal verbs: look')==3 and out['was'].get('Phrasal verbs: make')==1, 'the app is told which hidden scenes the kept one replaces', out['was'])
    out['scenes']=sorted((g['category'], g['title'], g['word_count'], g.get('stage'), g.get('cefr'), g['level']) for g in gs)
    give=[g for g in gs if g['title']=='Phrasal verbs: give'][0]
    its=sorted(give['items'].values(), key=lambda x:(x['y'], x['x']))
    out['give_words']=[i['word'] for i in its]
    out['give_th']=its[0]['th']
    out['boxes']=[(i['x'], i['y'], i['w'], i['h']) for i in its]
    out['size']=(give['w'], give['h'])
    out['sent']=[(s['en'], s['words']) for s in give.get('sentences') or []][:2]
    cut=[g for g in gs if g['title']=='Phrasal verbs: cut'][0]
    out['cut_alts']=[i.get('alts') for i in cut['items'].values() if i['word']=='cut down on']
    exp=sorted(('phrasal-verbs', g['title'], len(g['words']), 'm13', 'B1', 'intermediate') for g in src['groups'])
    check(out['files']==20, '10 pictures and 10 JSON files made', out['files'])
    check('10' in out['result'] and 'ไม่รู้จักหมวด' not in out['result'], 'all 10 imported into the new category', out['result'])
    check(out['scenes']==exp, 'each scene: Phrasal Verbs, its words, ม.1–3 · B1', out['scenes'])
    check(out['give_words']==['give up','give in','give away','give back','give off','give out'] and out['give_th']=='ยอมแพ้, ล้มเลิก, เลิกทำ', 'the words in card order, with the Thai meaning', (out['give_words'], out['give_th']))
    check(out['crop_on'] and out['size']==(1200, 648) and all(abs(a-b)<=1 for a,b in zip(out['boxes'][0], (28, 128, 563, 152))) and abs(out['boxes'][-1][0]+out['boxes'][-1][2]-1172)<=1, 'boxes are the cards (edges kept)', (out['crop_on'], out['size'], out['boxes']))
    check(out['sent'] and out['sent'][0]==('My dad gave up smoking last year.', ['give up']), 'example sentences linked to the phrasal verb', out['sent'])
    check(out['cut_alts']==[['cut down']], '"cut down (on)": cut down on, or cut down', out['cut_alts'])
    # the full 130 list: 6 chapters updated in place (same id, new words after the old ones, a new picture), 8 new, 18 in all
    out['updated']=out['result2'].count('อัปเดตฉากเดิม')
    give2=[g for g in gs2 if g['id']==give['id']][0]
    its2=sorted(give2['items'].values(), key=lambda x:(x['y'], x['x']))
    out['give2']=(len(gs2), len({g['title'] for g in gs2}), give2['word_count'], [i['word'] for i in its2][:6] == out['give_words'], its2[-1]['word'], give2['img_ver'] > give['img_ver'], (give2['w'], give2['h']))
    out['all_words']=sum(g['word_count'] for g in gs2)
    check(out['updated']==6 and out['give2']==(18, 18, 9, True, 'give it up for', True, (1200, 988)) and out['all_words']==152,
          'full list: 6 chapters updated in place (same id), 8 new, 152 words', (out['updated'], out['give2'], out['all_words'], out['result2'][:400]))
    # 💬 Idioms: the same tool, no "GIVE + …" heading, 18 scenes with a picture on every card
    d2=tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/idioms.json'), d2], check=True, capture_output=True)
    ij=[json.load(open(f)) for f in sorted(glob.glob(d2+'/*.json'))]
    src2=json.load(open(os.path.join(ROOT,'tools/list-scenes/idioms.json')))
    out['idioms']=[(m['category'], len(m['items']), len(m['sentences'])) for m in ij]
    out['idiom_pics']=all(w.get('pic','').startswith('<svg') for g in src2['groups'] for w in g['words'])
    out['idiom_alts']=[i.get('alts') for m in ij for i in m['items'] if i['word']=="lose one's temper"]
    allid=[w['word'] for g in src2['groups'] for w in g['words']]
    out['idiom_n']=(len(ij), sum(n for _, n, _ in out['idioms']), all(n==k for _, n, k in out['idioms']), sorted({w for w in allid if allid.count(w)>1}))
    out['idiom_missing']=[w['word'] for g in src2['groups'][5:] for w in g['words'] if not any(f.lower() in w['en'].lower() for f in [w['word']]+w.get('alts',[]))]
    check(out['idiom_n']==(18, 177, True, []) and out['idiom_pics'] and out['idiom_alts']==[['lose your temper']] and not out['idiom_missing'],
          'Idioms: 18 scenes, 177 words, each with a sentence and a picture, none twice', (out['idiom_n'], out['idiom_pics'], out['idiom_alts'], out['idiom_missing']))
    # 🎯 Entrance exam ม.1: 6 scenes × 10 words, ป.5–6 · A2, every stage and level one the server accepts
    d3=tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/exam-m1.json'), d3], check=True, capture_output=True)
    mj=[json.load(open(f)) for f in sorted(glob.glob(d3+'/*.json'))]
    out['m1']=sorted({(m['category'], m['stage'], m['cefr'], m['level'], len(m['items']), len(m['sentences'])) for m in mj})
    # the sentence must hold the word (or one of its alts) for the fill-in game
    def holds(m):
        bad=[]
        for snt in m['sentences']:
            w=snt['words'][0]; it=[i for i in m['items'] if i['word']==w][0]
            forms=[w]+(it.get('alts') or [])
            if not any(f.lower().rsplit(' ',1)[0] in snt['en'].lower() for f in forms): bad.append(snt['en'])
        return bad
    out['m1_missing']=[b for m in mj for b in holds(m)]
    check(len(mj)==6 and out['m1']==[('exam-m1', 'p56', 'A2', 'beginner', 10, 10)] and not out['m1_missing'], 'Exam ม.1: 6 scenes × 10 words, ป.5–6 · A2, each sentence holds its word', (len(mj), out['m1'], out['m1_missing']))
    # 🔗 Phrasal verbs, the full 130 list: every word with a picture, each sentence holds its word, no word twice
    pj=[json.load(open(f)) for f in sorted(glob.glob(d5+'/*.json'))]
    allw=[w['word'] for g in full['groups'] for w in g['words']]
    out['pv_pics']=all(w.get('pic','').startswith('<svg') for g in full['groups'] for w in g['words'])
    old={w['word'] for g in v1['groups'] for w in g['words']}                     # set 1's sentences are in the past tense (gave up)
    out['pv_missing']=[b for m in pj for b in holds({**m, 'sentences':[x for x in m['sentences'] if x['words'][0] not in old]})] + [m['title'] for m in pj if len(m['sentences'])!=len(m['items'])]
    out['pv_twice']=sorted({w for w in allw if allw.count(w)>1})
    out['pv_replace']=sorted(m['title'].split(': ')[1] for m in pj if m.get('replace'))
    check(out['pv_pics'] and not out['pv_missing'] and not out['pv_twice'] and out['pv_replace']==['break','get','give','look','take','turn'],
          'Phrasal verbs: pictures, sentences that hold their word, no word twice, 6 chapters replace', (out['pv_pics'], out['pv_missing'], out['pv_twice'], out['pv_replace']))
    # 🧩 Synonyms: 26 scenes, more than 800 different words, none on two cards; the meaning starts with the word on the card
    d6=tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/synonyms.json'), d6], check=True, capture_output=True)
    sj=[json.load(open(f)) for f in sorted(glob.glob(d6+'/*.json'))]
    src6=json.load(open(os.path.join(ROOT,'tools/list-scenes/synonyms.json')))
    w6=[w for g in src6['groups'] for w in g['words']]
    every=[x.lower() for w in w6 for x in [w['head'], w['word']]+w.get('alts',[])]
    out['syn']=(len(sj), sum(len(m['items']) for m in sj), sum(len(m['sentences']) for m in sj), sorted({(m['category'], m['stage'], m['cefr']) for m in sj}))
    out['syn_words']=len(set(every)); out['syn_twice']=sorted({x for x in every if every.count(x)>1})
    out['syn_bad']=[w['head'] for w in w6 if len(w.get('alts',[]))>4 or not w.get('pic','').startswith('<svg') or w['word'].lower() not in w['en'].lower()]
    out['syn_th']=[i['word'] for m in sj for i in m['items'] if not (' = ' in i['th'] and len(i['th'])<=120)]
    check(out['syn']==(26, 262, 262, [('synonyms','m13','B1')]) and all(m.get('replace') for m in sj) and out['syn_words']>=800 and not out['syn_twice'] and not out['syn_bad'] and not out['syn_th'],
          'Synonyms: 26 scenes, 262 cards, over 800 words, none twice', (out['syn'], out['syn_words'], out['syn_twice'], out['syn_bad'], out['syn_th']))
    # 🌗 Antonyms: 13 scenes, 132 pairs, none twice or turned round
    d7=tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/antonyms.json'), d7], check=True, capture_output=True)
    nj=[json.load(open(f)) for f in sorted(glob.glob(d7+'/*.json'))]
    w7=[w for g in json.load(open(os.path.join(ROOT,'tools/list-scenes/antonyms.json')))['groups'] for w in g['words']]
    pairs=[frozenset((w['head'], w['word'])) for w in w7]
    out['ant']=(len(nj), sum(len(m['items']) for m in nj), sum(len(m['sentences']) for m in nj), len(set(pairs)), len({w['head'] for w in w7}), len({w['word'] for w in w7}), sorted({(m['category'], m['stage'], m['cefr']) for m in nj}))
    out['ant_bad']=[w['head'] for w in w7 if len(w.get('alts',[]))>4 or not w.get('pic','').startswith('<svg') or w['word'].lower() not in w['en'].lower()] + [i['word'] for m in nj for i in m['items'] if ' ↔ ' not in i['th']]
    check(out['ant']==(13, 132, 132, 132, 132, 132, [('antonyms','p56','A2')]) and not out['ant_bad'], 'Antonyms: 13 scenes, 132 pairs, none twice', (out['ant'], out['ant_bad']))
    # 🧱 Suffixes: 20 scenes, 158 cards, none twice; importing them again updates them
    d8=tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT,'tools/list-scenes/make.py'), os.path.join(ROOT,'tools/list-scenes/suffixes.json'), d8], check=True, capture_output=True)
    fj=[json.load(open(f)) for f in sorted(glob.glob(d8+'/*.json'))]
    w8=[w for g in json.load(open(os.path.join(ROOT,'tools/list-scenes/suffixes.json')))['groups'] for w in g['words']]
    out['suf']=(len(fj), sum(len(m['items']) for m in fj), sum(len(m['sentences']) for m in fj), len({w['word'] for w in w8}), sorted({(m['category'], m['stage'], m['cefr']) for m in fj}))
    out['suf_bad']=[w['word'] for w in w8 if len(w.get('alts',[]))>4 or not w.get('pic','').startswith('<svg') or w['word'].lower() not in w['en'].lower() or (w.get('head') and w['sign']!='→')]
    check(out['suf']==(20, 158, 158, 158, [('suffixes','m13','B1')]) and not out['suf_bad'] and all(m.get('replace') for m in fj), 'Suffixes: 20 scenes, 158 cards, none twice', (out['suf'], out['suf_bad']))
    check(out['cleared'][0]==0 and out['cleared'][1]==out['hid_view'][0] and out['cleared'][2:]==[[], True, 0] and 'กู้คืนไม่ได้' in out['ask'], '🧹 asks, then deletes the hidden repeats and nothing else', (out['cleared'], out['hid_view'], out['ask']))
    check(out['server']==[200, {'ok':True,'deleted':0}, 404], 'the server never deletes a published scene this way, and only for the admin', out['server'])
    check(out['was2']==out['was'], 'after deleting, the app is still told what they became', (out['was'], out['was2']))
    w10=[w for g in json.load(open(os.path.join(ROOT,'tools/list-scenes/collective-nouns.json')))['groups'] for w in g['words']]
    bad10=[w['word'] for w in w10 if len(w['alts'])>4 or not w['pic'].startswith('<svg') or w['word'].lower() not in w['en'].lower() or w['clue'].replace('?', w['alts'][0])!=w['word']]
    check(len(w10)==60 and len({w['word'] for w in w10})==60 and not bad10 and out['group']==[5, [(12, 12, True)], ['กลุ่มนักปั่นจักรยาน', ['peloton', 'a peloton', 'peloton of cyclists']]], 'group words: 60, imported with their sentences', (len(w10), bad10, out['group'], out['result10']))
    check('★' in out['group_ok'] and 'a peloton of cyclists' in out['group_ok'], 'the missing word alone is right, and the whole phrase is shown', out['group_ok'])
    # 🔑 Core 500: 196 words, each with a synonym (=) and an opposite (↔) card
    w9=[w for g in json.load(open(os.path.join(ROOT,'tools/list-scenes/core-500.json')))['groups'] for w in g['words']]
    out['core_cards']=(len(w9), len({w['head'] for w in w9}), sum(w.get('sign')=='↔' for w in w9), len({(w['head'], w['word']) for w in w9}))
    out['core_bad']=[(w['head'], w['word']) for w in w9 if len(w.get('alts',[]))>4 or not w.get('pic','').startswith('<svg') or w['word'].lower() not in w['en'].lower() or w['head'] in [w['word'], *w.get('alts',[])]]
    check(out['core_cards']==(392, 196, 196, 392) and not out['core_bad'], 'Core 500: 196 words, a synonym and an opposite each', (out['core_cards'], out['core_bad']))
    check(out['core']==(28, [(14, 14, True, 'm46', 'B1')]), 'Core 500: imported with every card and sentence', (out['core'], out['result9']))
    finish('picture library: word lists', out, errs)
asyncio.run(main())
