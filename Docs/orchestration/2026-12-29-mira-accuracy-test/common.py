import json,re
def spec():
    d={}
    for l in open("SPEC.md",encoding="utf-8"):
        m=re.match(r"- (\w+): (.+)",l.strip())
        if m: d[m[1]]=m[2]
    return d
D=spec(); LAB=list(D)
def jl(p): return [json.loads(l) for l in open(p,encoding="utf-8") if l.strip()]
def old72():
    from data72 import E,H
    return [dict(q=q,skill=l,lang="EN") for q,l in E]+[dict(q=q,skill=l,lang="HI") for q,l in H]
def score(name,rows,pred):
    ok=[p==r["skill"] for r,p in zip(rows,pred)]; f=lambda g:(sum(o for o,r in zip(ok,rows) if g(r)),sum(1 for r in rows if g(r)))
    s=lambda t:f"{t[0]}/{t[1]}={100*t[0]/max(1,t[1]):.1f}%"
    print(name,"| all",s(f(lambda r:1)),"| EN",s(f(lambda r:r["lang"]=="EN")),"| HI",s(f(lambda r:r["lang"]=="HI")),"| advice",s(f(lambda r:r["skill"]=="advice_request")),flush=True)
    return sum(ok)/len(ok)
