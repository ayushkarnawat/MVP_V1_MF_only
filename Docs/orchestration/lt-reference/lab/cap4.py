from lib import *; import urllib.request
async def one(b,kind):
    c=await ctx(b); pg=await c.new_page(); await pg.goto(FE[kind]+'/portfolio'); await pg.wait_for_timeout(500 if kind=='x' else 12000 if kind=='now' else 3500)
    t=time.perf_counter(); await pg.goto(FE[kind]+'/portfolio',wait_until='commit'); await pg.wait_for_timeout(3000); await pg.screenshot(path=OUT+f'pf_{kind}_3.png')
    y=await pg.evaluate("(()=>{const m=[...document.querySelectorAll('*')].filter(e=>getComputedStyle(e).overflowY=='auto'&&e.scrollHeight>e.clientHeight+50)[0]||document.scrollingElement; m.scrollTo(0,520); return m.tagName})()"); await pg.wait_for_timeout(200); await pg.screenshot(path=OUT+f'fam_{kind}_3.png'); print(kind,f'{time.perf_counter()-t:.1f}'); await c.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); await one(b,'after'); await one(b,'now'); await b.close()
asyncio.run(main())
