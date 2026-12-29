from common import *
import numpy as np
R=jl("test.jsonl"); y=[r["skill"] for r in R]
for t in ("q4b","gemma","q9b","q2b"):
    try: g=json.load(open(f"g_{t}_test.json"))
    except Exception as e: print(t,"none"); continue
    for k in (3,1):
        A=[];O=[];T=[];L={"EN":[0,0],"HI":[0,0]}
        for s in (1,2,3):
            P=np.load(f"p_hing_{s}_test.npy"); tp=[[LAB[j] for j in np.argsort(-P[i])] for i in range(300)]
            a=[i for i in range(300) if g[i] in tp[i][:k]]; ok=[i for i in a if g[i]==y[i]]; A.append(len(a));O.append(len(ok))
            # offered when it asks: the language model's pick plus the checker's top two
            off=[i for i in range(300) if i not in set(a) and y[i] in {g[i],*tp[i][:2]}]; T.append(len(ok)+len(off))
            for l in L:
                L[l][0]+=sum(R[i]["lang"]==l for i in ok); L[l][1]+=sum(R[i]["lang"]==l for i in a)
        print(t,"top",k,"answers",A,f"{sum(A)/9:.1f}%","right",O,f"{100*sum(O)/sum(A):.1f}%","wrong",[x-z for x,z in zip(A,O)],"right or a tap",f"{sum(T)/9:.1f}%",{l:f"{100*v[0]/v[1]:.1f}" for l,v in L.items()})
