# The admin page's file answers 404 "keep for a year" once (as when it is opened while a new version is still spreading):
# when the file is there, the page must open again — with and without the service worker.
# A small server in front of wrangler plays that part. (No pg.route here: Playwright turns the browser's cache off with it.)
import asyncio, re, threading, urllib.request, urllib.error, http.server
from playwright.async_api import async_playwright
from common import *
PORT=8791; ORIGIN=f'http://localhost:{PORT}'; YEAR='public, max-age=31536000, immutable'
state={'missing':True, 'hits':[]}
class Front(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def reply(self, status, headers, body):
        self.send_response(status)
        for k,v in headers: self.send_header(k,v)
        self.send_header('content-length',str(len(body))); self.end_headers()
        if self.command!='HEAD': self.wfile.write(body)
    def go(self):
        n=int(self.headers.get('content-length') or 0); data=self.rfile.read(n) if n else None
        if self.path.startswith('/assets/admin-page') and '.js' in self.path:
            state['hits'].append('missing' if state['missing'] else 'there')
            if state['missing']: return self.reply(404, [('cache-control',YEAR)], b'')
        up = FAKE if re.match(r'/(auth|rest|realtime|storage)/v1',self.path) else SERVER
        r=urllib.request.Request(up+self.path, data=data, method=self.command, headers={k:v for k,v in self.headers.items() if k.lower() not in ('host','accept-encoding','content-length','connection')})
        try: x=urllib.request.urlopen(r)
        except urllib.error.HTTPError as e: x=e
        except Exception: return self.reply(502, [], b'')
        body=x.read(); ct=x.headers.get('content-type','')
        if 'javascript' in ct: body=body.replace(SUPA.encode(), ORIGIN.encode())   # sign-in goes to the fake Supabase
        self.reply(x.status, [(k,v) for k,v in x.headers.items() if k.lower() not in ('content-length','transfer-encoding','connection','content-encoding','date','server','etag')], body)
    do_GET=do_POST=do_PUT=do_PATCH=do_DELETE=do_HEAD=do_OPTIONS=go
async def until(pg, sel, ms=15000):
    try: await pg.wait_for_selector(sel, timeout=ms); return True
    except Exception: return False
async def main():
    s=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),Front); threading.Thread(target=s.serve_forever,daemon=True).start()
    async with async_playwright() as p:
        b=await launch(p); errs=[]; out={}
        for name,sw in (('without service worker','block'),('with service worker','allow')):
            state.update(missing=True, hits=[])
            ctx=await b.new_context(locale='th-TH', viewport={'width':1200,'height':900}, service_workers=sw); pg=await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(ORIGIN+'/app'); await pg.wait_for_timeout(800)
            if sw=='allow': await pg.evaluate('navigator.serviceWorker.ready'); await pg.reload(); await pg.wait_for_timeout(800)
            await pg.click('#acctBtn'); await pg.fill('.mbox input[type=email]','boss@piccab.th'); await pg.click('.mbox button.primary'); await pg.wait_for_timeout(400)
            await pg.type('.mbox input.code','123456'); await pg.press('.mbox input.code','Enter'); await pg.wait_for_timeout(2500)
            await pg.click('#acctBtn'); await pg.click('#mbox button:has-text("ดูแลระบบ")')
            o=out[name]={'failed':await until(pg,'#adminView .err')}
            state['missing']=False                                        # the new version has arrived
            await pg.click('#adminView button:has-text("โหลดใหม่")')
            o['opened']=await until(pg,'#adminView .admtabs'); o['hits']=state['hits'][:]
            await pg.screenshot(path=shot(f'missing_{sw}.png')); await ctx.close()
        await b.close()
    for name,o in out.items():
        check(o['failed'], f'{name}: a missing file shows the message', o)
        check(o['opened'], f'{name}: "โหลดใหม่" opens the admin page once the file is there', o)
    finish('missing_file', out, errs)
asyncio.run(main())
