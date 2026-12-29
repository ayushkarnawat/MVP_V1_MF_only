from common import *
import re
from collections import Counter
n=lambda s:set(re.sub(r"[^a-z0-9 ]"," ",s.lower()).split())
te=[n(r["q"]) for r in jl("test.jsonl")+old72()]; tr=jl("train_open.jsonl")
k=[r for r in tr if n(r["q"]) and max(len(n(r["q"])&t)/len(n(r["q"])|t) for t in te)<.6]
open("train_open_clean.jsonl","w",encoding="utf-8",newline="\n").write("\n".join(json.dumps(r,ensure_ascii=False) for r in k)+"\n")
print(len(tr),"->",len(k),Counter(r["lang"] for r in k),"fewest",Counter(r["skill"] for r in k).most_common()[-4:])
