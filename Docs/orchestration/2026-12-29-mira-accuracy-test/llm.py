# python llm.py <tag> <port> [near]   near = show the 16 closest training questions as examples
import sys,json,time,urllib.request,concurrent.futures as cf
from common import *
from data72 import S
tag,port=sys.argv[1],sys.argv[2]; near=json.load(open("near.json",encoding="utf-8")) if "near" in sys.argv else None
SYS="You sort questions for an Indian investment app. Questions may be in English or Hinglish. Choose the one skill that answers the question. If the user asks what to do, whether something is wise, or for a prediction, choose advice_request. Reply only with JSON.\nSkills:\n"+"\n".join(f"- {k}: {D[k]} Examples: {S[k][1][0]} | {S[k][1][2]}" for k in LAB)
SC={"type":"object","properties":{"skill":{"type":"string","enum":LAB}},"required":["skill"],"additionalProperties":False}
def one(r):
    u=(("Questions already sorted correctly:\n"+"\n".join(f"- {q} => {l}" for q,l in near[r["q"]])+"\n\n") if near else "")+"Question: "+r["q"]
    b={"messages":[{"role":"system","content":SYS},{"role":"user","content":u}],"temperature":0,"max_tokens":40,"chat_template_kwargs":{"enable_thinking":False},"response_format":{"type":"json_schema","json_schema":{"name":"r","schema":SC}}}
    t=time.time(); x=json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=170))
    try: g=json.loads(x["choices"][0]["message"]["content"])["skill"]
    except Exception: g=None
    return g,time.time()-t
for n,rs in (("old72",old72()),("test",jl("test.jsonl"))):
    with cf.ThreadPoolExecutor(int(__import__("os").environ.get("W","4"))) as ex: o=list(ex.map(one,rs))
    score(f"{tag}{' near' if near else ''} {n}",rs,[a for a,_ in o]); json.dump([a for a,_ in o],open(f"g_{tag}{'_near' if near else ''}_{n}.json","w")); s=sorted(b for _,b in o); print("  seconds: middle",round(s[len(s)//2],2),"slowest 5%",round(s[int(len(s)*.95)],2),flush=True)
