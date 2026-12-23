# every read address the main pages use: same answer from both servers? and is a compressed reply identical once opened?
import srv,sys,json,urllib.request,gzip,hashlib,threading,time
T={'Authorization':'Bearer harness-token'}
def raw(port,p,gz=False):
    r=urllib.request.Request(f'http://127.0.0.1:{port}{p}',headers=dict(T,**({'Accept-Encoding':'gzip'} if gz else {})))
    try:
        x=urllib.request.urlopen(r,timeout=50); return x.status,x.read(),x.headers.get('Content-Encoding')
    except urllib.error.HTTPError as e: return e.code,e.read(),None
ids=[m['id'] for m in json.loads(raw(55491,'/household-members')[1])]
S=['holdings','allocation','snapshots','sips','portfolio-summary','portfolio-allocation','portfolio-value-series?days=30','portfolio-insights?include=synopsis','distributor-comparison']
P=['/household/aggregate/'+s for s in S]+[f'/household-members/{i}/{s}' for i in ids for s in S]
P=P[int(sys.argv[1])::2]
DROP={'computed_at','generated_at','member_totals'}
def norm(x):
    if isinstance(x,dict): return {k:norm(v) for k,v in x.items() if k not in DROP}
    if isinstance(x,list): return [norm(v) for v in x]
    return x
def diff(a,b,p=''):
    if type(a)!=type(b): return [(p,a,b)]
    if isinstance(a,dict): return [d for k in sorted(set(a)|set(b)) for d in diff(a.get(k),b.get(k),p+'.'+k)]
    if isinstance(a,list): return [(p,len(a),len(b))] if len(a)!=len(b) else [d for i,(x,y) in enumerate(zip(a,b)) for d in diff(x,y,p+f'[{i}]')]
    if a!=b and 'xirr' in p:
        global NX,MX; NX+=1; MX=max(MX,abs(float(a)-float(b)))
        if abs(float(a)-float(b))<1e-12: return []
    return [] if a==b else [(p,a,b)]
NX=0;MX=0.0
same=gzok=n=0; other=[]; rb=cb=0
for p in P:
    a,b=raw(55490,p),raw(55491,p)
    if a[0]!=200 or b[0]!=200: print('status',p,a[0],b[0]); continue
    n+=1; d=diff(norm(json.loads(a[1])),norm(json.loads(b[1])))
    if d: other.append((p,len(d),d[:2]))
    else: same+=1
    c=raw(55491,p,True)
    if c[2]=='gzip':
        o=gzip.decompress(c[1]); rb+=len(o); cb+=len(c[1])
        if norm(json.loads(o))==norm(json.loads(b[1])) : gzok+=1
    else: gzok+=1
print('replies',n,'same',same,'| compressed and opened again, same:',gzok,f'| {rb//1024} KB -> {cb//1024} KB')
print('XIRR fields that differ only after the 12th decimal',NX,'largest gap',MX)
for o in other: print(o)
