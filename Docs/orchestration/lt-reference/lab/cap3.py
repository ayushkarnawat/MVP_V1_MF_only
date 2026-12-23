# history page (LT-6), slow line (LT-7), admin pages (LT-12)
from lib import *; from cap2 import assets,CORS,H,SRC; import subprocess,srv,re,mimetypes
ENV=dict(os.environ,DATABASE_URL='postgresql+psycopg2://postgres@127.0.0.1:55471/lt')
def sql(q): return subprocess.run([os.path.expanduser('~/pg16/x/pgserver/pginstall/bin/psql'),'-h','127.0.0.1','-p','55471','-U','postgres','lt','-Atqc',q],capture_output=True,text=True).stdout.strip()
async def hist(b,kind):
    srv.start(kind); api={'now':'55490','after':'55491'}[kind]; import urllib.request
    def ask():
        t=time.perf_counter(); j=json.loads(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{api}/household/aggregate/snapshots',headers={'Authorization':'Bearer harness-token'})).read()); L=j if isinstance(j,list) else next(v for v in j.values() if isinstance(v,list)); return f'{1000*(time.perf_counter()-t):.0f} ms, incomplete {sum(bool(x.get("is_partial")) for x in L)}', sql('select max(computed_at) from portfolio_snapshots')
    sid=sql("select f.scheme_id from folios f join transactions t on t.folio_id=f.id group by 1 order by min(t.date) limit 1"); F=sql(f"select min(t.date) from transactions t join folios f on f.id=t.folio_id where f.scheme_id='{sid}'")
    sql(f"drop table if exists keep_nav; create table keep_nav as select * from nav_history where scheme_id='{sid}' and date < date '{F}'+300; delete from nav_history where scheme_id='{sid}' and date < date '{F}'+300; delete from portfolio_snapshots"); sql("notify x")
    a=[ask() for _ in range(3)]; print(kind,'gap: visits',[x[0] for x in a],'rebuilt on visit 2, 3:',a[1][1]!=a[0][1],a[2][1]!=a[1][1]); c=await ctx(b); pg=await c.new_page(); t=time.perf_counter()
    D=[]; pg.on('requestfinished',lambda q:D.append(time.perf_counter()-t) if '/snapshots' in q.url and q.method=='GET' else None)
    await pg.goto(FE[kind]+'/portfolio/mutual-funds/history',wait_until='commit'); await pg.wait_for_timeout(max(0,3000-(time.perf_counter()-t)*1000)); await pg.screenshot(path=OUT+f'hist_{kind}_3.png')
    for _ in range(80):
        if '₹' in await pg.inner_text('main'): break
        await pg.wait_for_timeout(250)
    print('history',kind,'answers at',[round(x,1) for x in D],f'shown after {time.perf_counter()-t:.1f} s',(await pg.inner_text('main'))[:160].replace(chr(10),' | ')); await pg.wait_for_timeout(500); await pg.screenshot(path=OUT+f'hist_{kind}_done.png'); open(OUT+f'hist_{kind}.txt','w').write(await pg.inner_text('main')); await c.close()
    sql('insert into nav_history select * from keep_nav; drop table keep_nav'); x=ask(); print(kind,'price arrived:',x[0],'rebuilt',x[1]!=a[2][1]); y=ask(); print(kind,'next visit',y[0],'rebuilt',y[1]!=x[1])
async def slow(b,gz):
    os.environ['LAB_GZIP']='1' if gz else '0'; srv.start('after')
    c=await ctx(b); pg=await c.new_page(); await pg.goto(FE['after']+'/explore'); await pg.wait_for_timeout(2500)
    s=await c.new_cdp_session(pg); await s.send('Network.enable'); await s.send('Network.emulateNetworkConditions',{'offline':False,'latency':80,'downloadThroughput':2e6/8,'uploadThroughput':1e6/8})
    B=[0]; s.on('Network.loadingFinished',lambda e:B.__setitem__(0,B[0]+e['encodedDataLength'])); 
    t=time.perf_counter(); await pg.evaluate("history.pushState({},'','/portfolio/mutual-funds');dispatchEvent(new PopStateEvent('popstate'))")
    await pg.wait_for_timeout(max(0,1700-(time.perf_counter()-t)*1000)); n='gz' if gz else 'plain'; await pg.screenshot(path=OUT+f'slow_{n}.png')
    await pg.wait_for_function("/12\\.9%/.test(document.querySelector('main').innerText)&&/At a glance/.test(document.body.innerText)",timeout=20000); print('slow line',n,f'{time.perf_counter()-t:.1f} s',B[0]//1024,'KB'); await pg.wait_for_timeout(800); await pg.screenshot(path=OUT+f'slow_{n}_done.png'); open(OUT+f'slow_{n}.txt','w').write(await pg.inner_text('main')); await c.close()
async def admin(b):
    ts=open(SRC+'admin/features/today/fixtures.ts').read()
    js="""const ts=require('typescript'),fs=require('fs');const load=(f,req)=>{const m={exports:{}};new Function('module','exports','require',ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{module:1,target:9}}).outputText)(m,m.exports,req);return m.exports};
const c=load('src/admin/features/today/todayCopy.ts',()=>({}));const t=load('src/admin/features/today/fixtures.ts',()=>c);const s=load('src/admin/features/system/fixtures.ts',()=>({}));console.log(JSON.stringify({t:t.todayAttention,m:t.meOwner,s:s.systemMockup}))"""
    x=subprocess.run([os.path.expanduser('~/.nvm/versions/node/v20.20.2/bin/node'),'-e',js],cwd=H+'fe2',capture_output=True,text=True); print(x.stderr[:300]); J=json.loads(x.stdout)
    J['m']['name']='A. Owner'
    for sch in ('light','dark'):
        c=await ctx(b,sch); pg=await c.new_page()
        async def m(r):
            k=r.request.url.split('/admin/api')[1].split('?')[0]; await r.fulfill(status=200,json=J['m'] if k=='/me' else J['t'] if k=='/today' else J['s'] if k=='/system' else {})
        await c.route('**/admin/api/**',m)
        for path,n in (('/admin','today'),('/admin/speed','speed')):
            await pg.goto('http://127.0.0.1:55497'+path); await pg.wait_for_timeout(1800)
            if n=='today': await pg.evaluate("[...document.querySelectorAll('nav a, aside a')].filter(a=>a.textContent.trim()=='Page speed').forEach(a=>(a.closest('li')||a).remove())")
            await pg.screenshot(path=OUT+f'admin_{n}_{sch}.png')
        await c.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); w=sys.argv[1]
        if w=='h': await hist(b,'after'); await hist(b,'now')
        if w=='l': await slow(b,True); await slow(b,False)
        if w=='d': await admin(b)
        await b.close()
if sys.argv[1] in 'hld': asyncio.run(main())
