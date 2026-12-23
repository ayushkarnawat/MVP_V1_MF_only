from lib import *; import re,mimetypes
SRC=os.path.expanduser('~/lt-harness/fe2/src/'); H=os.path.expanduser('~/lt-harness/')
CORS={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'}
fx=lambda p:json.loads(open(SRC+p).read().replace('Nippon India ETF Gold BeES','Invented Gold ETF').replace('SBI Gold Fund Direct Growth','Invented Gold Fund - Direct Growth').replace('Example Held Flexi','Aravalli Flexi').replace('Example Mutual Fund','Aravalli Mutual Fund'))
API={'now':'http://127.0.0.1:55490','after':'http://127.0.0.1:55491'}
async def assets(c,kind):
    d={'now':'dist-fe','after':'dist-fe2'}[kind]
    async def f(r):
        p=H+d+r.request.url.split(':5549')[1][1:].split('?')[0]
        p=p if os.path.isfile(p) else H+d+'/index.html'
        await r.fulfill(status=200,body=open(p,'rb').read(),content_type=mimetypes.guess_type(p)[0] or 'text/html')
    await c.route(FE[kind]+'/**',f)
async def through(r):
    if r.request.method=='OPTIONS': return await r.fulfill(status=204,headers=dict(CORS,**{'access-control-allow-headers':'authorization,content-type'}))
    try: x=await r.fetch()
    except Exception: return
    h={k:v for k,v in x.headers.items() if k not in('content-encoding','content-length')}; h['access-control-allow-origin']='*'; h.pop('access-control-allow-credentials',None); await r.fulfill(status=x.status,headers=h,body=await x.body())
EXM={'overview':'overview_report_ready','calc-series':'calc_series','portfolio-fit':'portfolio_fit','score':'score','holdings-changes':'holdings_changes','months':'holdings_months','sectors':'sector_history','growth':'growth','returns':'returns','scenarios':'scenarios','rolling-stats':'rolling_stats','similar':'similar','scheme-details':'scheme_details','watchlist':'watchlist','manager':'manager','risk':'risk'}
async def explore(b,kind):
    c=await ctx(b,h=1000); await assets(c,kind); pg=await c.new_page(); R=[]
    async def m(r):
        u=r.request.url.split('?')[0]; k=u.rstrip('/').split('/')[-1]
        if r.request.method=='OPTIONS': return await through(r)
        if '/fund-page/' in u and k=='summary': j=fx('features/explore/fixtures/summary_held.json')
        elif '/explore/' in u and k in EXM: j=fx(f'features/explore/fixtures/{EXM[k]}.json'); R.append(k)
        elif '/explore/' in u or '/fund-page/' in u: R.append(k); return await r.fulfill(status=404,headers=CORS,json={'detail':'x'})
        else: return await through(r)
        await r.fulfill(status=200,headers=CORS,json=j)
    await c.route(API[kind]+'/**',m)
    await pg.goto(FE[kind]+'/explore/funds/33333333-1111-4111-8111-111111111111'); await pg.wait_for_timeout(4500); await pg.screenshot(path=OUT+f'ex_{kind}.png')
    n=len(R); el=await pg.evaluate("document.querySelectorAll('*').length"); print('explore',kind,'questions on opening',n,sorted(R),'elements',el)
    open(OUT+f'ex_{kind}.txt','w').write(await pg.locator('#ex-fund-panel-overview').inner_text())
    for t in ('portfolio','performance'):
        await pg.click(f'#ex-fund-tab-{t}'); await pg.wait_for_timeout(2500); open(OUT+f'ex_{kind}_{t}.txt','w').write(await pg.locator(f'#ex-fund-panel-{t}').inner_text()); await pg.screenshot(path=OUT+f'ex_{kind}_{t}.png')
    print('  after opening both tabs',kind,len(R)); await c.close()
async def stuck(b,kind):
    c=await ctx(b); await assets(c,kind); pg=await c.new_page(); N=[0]
    async def m(r):
        if '/analytics/' in r.request.url and r.request.method!='OPTIONS':
            N[0]+=1; return await r.fulfill(status=200,headers=CORS,json={'scope':'combined','recomputing':True,'sections':{}})
        await through(r)
    await c.route(API[kind]+'/**',m); await pg.clock.install()
    await pg.goto(FE[kind]+'/portfolio/mutual-funds/performance'); await pg.wait_for_timeout(2500)
    for _ in range(42 if kind=='after' else 40): await pg.clock.run_for(16000); await pg.wait_for_timeout(120)
    await pg.wait_for_timeout(600); await pg.screenshot(path=OUT+f'stuck_{kind}.png'); print('stuck',kind,'questions in about 11 minutes',N[0]); await c.close()
async def gold(b,kind):
    c=await ctx(b); await assets(c,kind); pg=await c.new_page(); N=[]
    async def m(r):
        u=r.request.url
        if r.request.method=='OPTIONS': return await through(r)
        if u.endswith('/auth/me'):
            x=await r.fetch(); j=await x.json(); j['flags']=dict(j.get('flags') or {},gold=True,real_estate=True); return await r.fulfill(status=200,headers=CORS,json=j)
        j=None
        if '/assets/consent' in u: j={'accepted':True,'version':'1','text':'x','accepted_at':'2026-12-01T00:00:00Z'}; N.append('yes?')
        elif '/gold/dashboard' in u: j=fx('features/gold/fixtures/gold_dashboard_family.json'); N.append('gold')
        elif '/gold/benchmark' in u: j=fx('features/gold/fixtures/gold_benchmark.json')
        elif '/gold/' in u or '/metals/' in u or '/real-estate' in u: return await r.fulfill(status=200,headers=CORS,json=[])
        if j is None: return await through(r)
        await asyncio.sleep(.5); await r.fulfill(status=200,headers=CORS,json=j)
    await c.route(API[kind]+'/**',m)
    await pg.goto(FE[kind]+'/portfolio/gold'); await pg.wait_for_timeout(3500); await pg.screenshot(path=OUT+f'gold_{kind}_done.png'); open(OUT+f'gold_{kind}.txt','w').write(await pg.inner_text('main'))
    await pg.evaluate("history.pushState({},'','/portfolio');dispatchEvent(new PopStateEvent('popstate'))"); await pg.wait_for_timeout(1500); await pg.evaluate("history.back()")
    await pg.wait_for_timeout(330); await pg.screenshot(path=OUT+f'gold_{kind}_back.png'); print('gold',kind,N); await c.close()
async def login(b,kind,scheme):
    c=await ctx(b,scheme,token=False); await c.add_init_script("localStorage.setItem('unifolio_theme','%s')"%scheme); pg=await c.new_page(); s=await c.new_cdp_session(pg); await s.send('Network.enable'); await s.send('Network.emulateNetworkConditions',{'offline':False,'latency':40,'downloadThroughput':10e6/8,'uploadThroughput':5e6/8})
    B=[0]; s.on('Network.loadingFinished',lambda e:B.__setitem__(0,B[0]+e['encodedDataLength'])); t=time.perf_counter()
    await pg.goto(FE[kind]+'/login',wait_until='commit'); await pg.wait_for_timeout(max(0,1300-(time.perf_counter()-t)*1000))
    try: await pg.screenshot(path=OUT+f'login_{kind}_{scheme}_1.3.png',timeout=4000)
    except Exception: print('blank',kind)
    await pg.wait_for_load_state('networkidle'); print('login',kind,scheme,f'{time.perf_counter()-t:.1f} s until nothing is left to load, {B[0]//1024} KB',pg.url); await pg.screenshot(path=OUT+f'login_{kind}_{scheme}_done.png'); await c.close()
async def logos(b,kind,scheme):
    c=await b.new_context(viewport={'width':1440,'height':900},color_scheme=scheme,device_scale_factor=2); await c.add_init_script("localStorage.setItem('unifolio_session_token','harness-token');localStorage.setItem('unifolio_theme','%s')"%scheme); pg=await c.new_page()
    await pg.goto(FE[kind]+'/home'); await pg.wait_for_timeout(3000); await pg.screenshot(path=OUT+f'logo_{kind}_{scheme}.png',clip={'x':0,'y':0,'width':300,'height':84})
    print('logo',kind,scheme,await pg.evaluate("[...document.images].filter(i=>/brand/.test(i.src)).map(i=>i.src.split('/').pop()+' '+i.naturalWidth+' shown '+i.getBoundingClientRect().width)")); await c.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); w=sys.argv[1]
        J={'a':[explore(b,k) for k in FE],'s':[stuck(b,k) for k in FE],'b':[gold(b,k) for k in FE]+[logos(b,k,s) for k in FE for s in ('light','dark')]} if w!='c' else {'c':[]}
        for x in await asyncio.gather(*J[w],return_exceptions=True):
            if x: print('ERR',repr(x)[:300])
        if w=='c':
            for k in FE: await login(b,k,'light')
            await login(b,'after','dark')
        await b.close()
import warnings; warnings.filterwarnings('ignore')
if __name__=="__main__": asyncio.run(main())
