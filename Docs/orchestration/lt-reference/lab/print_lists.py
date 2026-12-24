import os,sys,asyncio,time,re
sys.argv=['x','142']; P=os.path.expanduser('~/lt-harness/pages/'); src=open(P+'h_real2.py').read().split('async def main')[0]
FUNDS="Aravalli Large Cap,Nilgiri Flexi Cap,Konkan Mid Cap,Vindhya Small Cap,Sahyadri ELSS Tax Saver,Malabar Focused,Coral Balanced Advantage,Satpura Multi Cap,Deccan Value,Aravalli Mid Cap,Nilgiri Large Cap,Konkan Flexi Cap,Vindhya Multi Cap,Sahyadri Focused,Malabar Large Cap,Coral Small Cap,Satpura Contra,Deccan Flexi Cap,Aravalli Value,Nilgiri Small Cap".split(',')
exec(src)
def nm(k): return FUNDS[k]+' Fund - '+('Regular Plan - Growth' if k==3 else 'Direct Plan - IDCW' if k==11 else 'Direct Plan - Growth')
for r in stocks['rows']:
    for n,c in enumerate(r['contributing_funds']):
        k=F.index(c['scheme_id']); i=int(r['isin'][3:]); c['scheme_name']=nm(k); c['stock_weight_pct']=f'{max(0.11,9.4-i*0.061-n*0.37):.2f}'
fd=lambda k:dict(scheme_id=F[k],scheme_name=nm(k),current_value='1000.00')
overlap['pairs_above_low']=sorted([dict(fund_a=fd(a),fund_b=fd(b),overlap_pct=f'{71.4-1.3*(a*3+b):.1f}',common_stocks=[],common_total=48-a-b) for a in range(6) for b in range(a+1,9)],key=lambda x:-float(x['overlap_pct']))
an['sections']=dict(stock_holdings=sec(stocks),overlap=sec(overlap))
async def one(p,b,kind,port,s,sem):
    async with sem:
        pg=await b.new_page(ignore_https_errors=True,viewport={'width':680,'height':1000}); E=[]; pg.on('pageerror',lambda e:E.append(str(e)[:150]))
        async def api(r): await r.fulfill(status=200,headers={'access-control-allow-origin':'*','access-control-allow-headers':'*'},json=an if '/analytics/' in r.request.url else [])
        await pg.route('http://127.0.0.1:55491/**',api)
        t=time.perf_counter(); await pg.goto(url([s]).replace('http://127.0.0.1:55495',f'https://127.0.0.1:{port}'))
        await pg.wait_for_function("()=>document.documentElement.dataset.printReady||document.documentElement.dataset.printError",timeout=45000); txt=await pg.inner_text('body')
        await pg.emulate_media(media='print'); d=await pg.pdf(format='A4',print_background=True,prefer_css_page_size=True)
        f=f'/tmp/four_{kind}_{s}'; open(f+'.pdf','wb').write(d); open(f+'.txt','w').write(txt); print(kind,s,len(re.findall(rb'/Type /Page\b',d)),'pages',len(d)//1024,'KB',f'{time.perf_counter()-t:.1f} s',E[:2],flush=True); await pg.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--ignore-certificate-errors']); sem=asyncio.Semaphore(3)
        await asyncio.gather(*[one(p,b,k,port,s,sem) for k,port in (('old',55507),('new',55510)) for s in ('holdings-top-by-fund','holdings-all-stocks','overlap-common-holdings','overlap-top-pairs')]); await b.close()
asyncio.run(main())
