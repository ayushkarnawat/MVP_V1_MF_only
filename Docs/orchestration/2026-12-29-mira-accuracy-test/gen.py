# a free Apache-licensed model writes the training questions. python gen.py <port> <per skill per language>
import sys,json,random,re,urllib.request,concurrent.futures as cf
from common import *
from data72 import S
port,per=sys.argv[1],int(sys.argv[2]); random.seed(11)
STY=["short and blunt","in lower case with a typo or two","long, with some background first","indirect, without the obvious keyword","polite and formal","worried or annoyed","about a named fund or a family member","using an Indian amount or date"]
def ask(a):
    k,lang,st,i=a; near="; ".join(f"{x}: {D[x].split('.')[0]}" for x in random.Random(i).sample([l for l in LAB if l!=k],4))
    L="plain Indian English" if lang=="EN" else "Hinglish: Hindi typed in English letters, mixed with English finance words. Never Devanagari script"
    u=f"Write 8 different questions a user of an Indian investment app could type.\nTopic: {D[k]}\nExamples of the topic: {' | '.join(S[k][1])}\nLanguage: {L}.\nStyle: {st}.\nDo not write questions about these other topics: {near}.\nEach question on its own line. No numbering, no other text."
    b={"messages":[{"role":"user","content":u}],"temperature":.9,"top_p":.95,"seed":i,"max_tokens":420,"chat_template_kwargs":{"enable_thinking":False}}
    x=json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=170))
    out=[re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*","",l).strip().strip('"') for l in x["choices"][0]["message"]["content"].split("\n")]
    return [dict(q=q,skill=k,lang=lang) for q in out if 6<len(q)<260 and not re.search(r"[\u0900-\u097F]",q)]
n=-(-per//8); jobs=[(k,g,STY[j%8],hash((k,g,j))%10**6) for k in LAB for g in ("EN","HI") for j in range(n*(2 if k=="advice_request" else 1))]
seen=set(); c=0
with open("train_open.jsonl","w",encoding="utf-8",newline="\n") as f, cf.ThreadPoolExecutor(4) as ex:
    for rs in ex.map(ask,jobs):
        for r in rs:
            t=re.sub(r"\W+"," ",r["q"].lower()).strip()
            if t not in seen: seen.add(t); f.write(json.dumps(r,ensure_ascii=False)+"\n"); c+=1
        f.flush()
print("written",c)
