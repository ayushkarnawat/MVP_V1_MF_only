import asyncio,time,sys,json,os
from playwright.async_api import async_playwright
OUT='/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad/v6/shots/'; os.makedirs(OUT,exist_ok=True)
FE={'now':'http://127.0.0.1:55495','after':'http://127.0.0.1:55496'}
async def ctx(b,scheme='light',h=900,token=True):
    c=await b.new_context(viewport={'width':1440,'height':h},color_scheme=scheme)
    if token: await c.add_init_script("localStorage.setItem('unifolio_session_token','harness-token');localStorage.setItem('unifolio_theme','%s')"%scheme)
    async def ext(r):
        u=r.request.url
        await (r.continue_() if '127.0.0.1' in u or u.startswith('data:') or 'fonts.g' in u else r.abort())
    await c.route('**/*',ext); return c
