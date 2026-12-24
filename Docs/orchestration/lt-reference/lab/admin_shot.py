import sys,os,subprocess,json,asyncio
sys.path.insert(0,os.path.expanduser('~/lt-harness/pages'))
from playwright.async_api import async_playwright
R=os.path.expanduser('~/cr6-fe-ag-lt-3')
js="""const ts=require('typescript'),fs=require('fs');const load=(f,req)=>{const m={exports:{}};new Function('module','exports','require',ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{module:1,target:9}}).outputText)(m,m.exports,req);return m.exports};
const c=load('src/admin/features/today/todayCopy.ts',()=>({}));const t=load('src/admin/features/today/fixtures.ts',()=>c);const s=load('src/admin/features/speed/fixtures.ts',()=>({}));console.log(JSON.stringify({m:t.meOwner,t:t.todayAttention,s:s.pageSpeedFixture,e:s.pageSpeedEmptyFixture}))"""
x=subprocess.run([os.path.expanduser('~/.nvm/versions/node/v20.20.2/bin/node'),'-e',js],cwd=R,capture_output=True,text=True); print(x.stderr[:400]); J=json.loads(x.stdout); J['m']['name']='A. Owner'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for sch in ('light','dark'):
            c=await b.new_context(viewport={'width':1440,'height':900},color_scheme=sch); await c.add_init_script(f"try{{localStorage.setItem('unifolio_theme','{sch}')}}catch(e){{}}"); pg=await c.new_page(); pg.on('pageerror',lambda e:print('ERR',str(e)[:200]))
            async def m(r):
                u=r.request.url.split('/admin/api')[1]; k=u.split('?')[0]
                if k=='/page-speed' and 'week=last' in u: return await r.fulfill(status=500,json={'detail':'x'})
                await r.fulfill(status=200,json=J['m'] if k=='/me' else J['t'] if k=='/today' else (dict(J['e'],week='4') if 'week=4' in u else J['s']) if k=='/page-speed' else {})
            await c.route('**/admin/api/**',m); await pg.goto('http://127.0.0.1:55511/admin/speed'); await pg.wait_for_timeout(1500); await pg.screenshot(path=f'{sys.argv[1]}/adm_{sch}.png')
            if sch=='light':
                for n in ('Last week','Last 4 weeks'):
                    await pg.get_by_role('tab',name=n).click(); await pg.wait_for_timeout(500); print(n,'|',(await pg.inner_text('main'))[:260].replace('\n',' | '))
            await c.close()
        await b.close()
asyncio.run(main())
