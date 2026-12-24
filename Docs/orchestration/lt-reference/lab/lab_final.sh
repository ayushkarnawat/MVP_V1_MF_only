# M-5: today's code (A) against the finished build (B), same database. bash lab_final.sh <this folder> <lt-int backend>
L="$1"; I="$2"; H=~/lt-harness; R=$H/run/final.txt; : > $R; P=~/cr-venv/bin/python; export MEASURE_TOKEN=harness-token
mkdir -p $H/fin; rsync -a --exclude pytest_tmp --exclude .venv --exclude __pycache__ "$I/" $H/fin/; cp "$L"/*.py $H/fin/
cd $H/fin; export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt
$P -c "
from sqlalchemy import create_engine; import os
from app.models.page_speed import PageSpeed
PageSpeed.__table__.create(create_engine(os.environ['DATABASE_URL']), checkfirst=True)" >> $R 2>&1
: > $H/run/servers; cd $H/be; bash "$L/lab_up.sh" "" "" >> $R; kill $(tail -1 $H/run/servers); sleep 1
export ALLOWED_ORIGINS=https://127.0.0.1:55510
cd $H/fin; setsid nohup ~/cr-venv/bin/uvicorn h_fin:app --port 55491 --log-level warning > $H/run/b.log 2>&1 & echo $! >> $H/run/servers
for i in $(seq 60); do curl -s -o /dev/null 127.0.0.1:55491/health && break; sleep .5; done
cd $H/fin; C="curl -s 127.0.0.1:55490/lab/cold 127.0.0.1:55491/lab/cold"
m(){ echo "## $1" >> $R; shift; $P scripts/measure_pages.py --base http://127.0.0.1:55490 --base-b http://127.0.0.1:55491 --same --out $H/run/mf.json "$@" >> $R 2>&1; $P -c "
import json
for k,v in json.load(open('$H/run/mf.json'))['pages'].items():
    s=sorted({(d['address'][-60:],p) for d in v['differences'] for p in d['paths']}); print('   diff',k,len(s),s[:14]) if s else None" >> $R; }
m "repeat visit" --pages overview,portfolio,analytics,home,history,explore-fund --repeat 10
m "first visit" --pages overview,portfolio,home --repeat ${COLDN:-5} --cold-cmd "$C"
sleep 65; $P -c "
from sqlalchemy import create_engine,text; import os
for r in create_engine(os.environ['DATABASE_URL']).connect().execute(text('select part,count,slow_count,total_ms,max_ms from page_speed order by total_ms desc limit 6')): print('   page_speed',tuple(r))" >> $R 2>&1
# LT-12: what the counting itself costs per request
$P -c "
import asyncio, statistics, time
from app.services.admin.page_speed import PageSpeedMiddleware
async def app(scope, receive, send):
    await send({'type':'http.response.start','status':200,'headers':[]}); await send({'type':'http.response.body','body':b'{}'})
async def go(a):
    async def rcv(): return {'type':'http.request','body':b'','more_body':False}
    async def snd(m): pass
    t=time.perf_counter()
    for _ in range(20000): await a({'type':'http','method':'GET','path':'/household/aggregate/portfolio-summary','headers':[]}, rcv, snd)
    return (time.perf_counter()-t)/20000*1000
async def main(): print('   LT-12 costs', round(await go(PageSpeedMiddleware(app))-await go(app),4), 'ms per request')
asyncio.run(main())" >> $R 2>&1
# the finished front end: build, then three full PDF reports in a row, and the login page's size
export PATH=$HOME/.nvm/versions/node/v20.20.2/bin:$PATH VITE_API_BASE_URL=http://127.0.0.1:55491
rm -rf $H/fe-fin; mkdir $H/fe-fin; rsync -a --exclude node_modules --exclude dist --exclude dist-admin "$I/../frontend/" $H/fe-fin/; ln -s ~/cr6-fe/node_modules $H/fe-fin/node_modules
cd $H/fe-fin; node_modules/.bin/vite build --outDir ../dist/fin --emptyOutDir 2>&1 | grep -iE "error|built" >> $R
cd $H; setsid nohup node "$L/web2.mjs" run 55510=dist/fin > run/web_fin.log 2>&1 & W=$!; sleep 2
cd $H/fin; $P lab_report.py fin 3 >> $R 2>&1; kill $W
tail -3 $H/run/b.log >> $R; kill $(cat $H/run/servers) $(cat $H/run/mf); echo DONE >> $R; cat $R
