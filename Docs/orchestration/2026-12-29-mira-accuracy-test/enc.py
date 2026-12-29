# python enc.py <hf id> <tag> [seed] [epochs] [lr] [extra jsonl...]
import sys,json,random,time,torch,numpy as np
from common import *
from transformers import AutoTokenizer,AutoModelForSequenceClassification,get_linear_schedule_with_warmup
mid,tag=sys.argv[1:3]; seed=int(sys.argv[3]) if len(sys.argv)>3 else 1; ep=int(sys.argv[4]) if len(sys.argv)>4 else 8; lr=float(sys.argv[5]) if len(sys.argv)>5 else 5e-5
random.seed(seed); torch.manual_seed(seed); t0=time.time()
tr=jl("train_open_clean.jsonl"); [tr.extend(jl(p)) for p in sys.argv[6:]]
te=jl("test.jsonl"); o=old72(); seen={r["q"].lower().strip() for r in te+o}; n0=len(tr); tr=[r for r in tr if r["q"].lower().strip() not in seen]; print("dropped exact test copies from training:",n0-len(tr))
random.Random(7).shuffle(tr); va=tr[:200]; tr=tr[200:]; LIM=int(__import__("os").environ.get("LIM","0")); tr=tr[:LIM] if LIM else tr
tok=AutoTokenizer.from_pretrained(mid); m=AutoModelForSequenceClassification.from_pretrained(mid,num_labels=len(LAB),dtype=torch.float32,use_kernels=False).cuda()
pre="query: " if "e5" in mid else ""
def bat(rs): return tok([pre+r["q"] for r in rs],padding=True,truncation=True,max_length=80,return_tensors="pt").to("cuda")
B=32; steps=ep*((len(tr)+B-1)//B); nd=("bias","LayerNorm","norm"); P=list(m.named_parameters())
opt=torch.optim.AdamW([{"params":[p for n,p in P if "classifier" in n],"lr":lr*10,"weight_decay":.01},{"params":[p for n,p in P if "classifier" not in n],"lr":lr,"weight_decay":.01}]); sch=get_linear_schedule_with_warmup(opt,steps//10,steps); lf=torch.nn.CrossEntropyLoss(label_smoothing=.05)
bf=torch.cuda.is_bf16_supported()
def pr(rs):
    m.eval(); out=[]
    with torch.no_grad():
        for i in range(0,len(rs),64):
            with torch.autocast("cuda",dtype=torch.bfloat16,enabled=bf): lg=m(**bat(rs[i:i+64])).logits
            out.append(lg.float().softmax(-1).cpu())
    return torch.cat(out).numpy()
for e in range(ep):
    m.train(); random.shuffle(tr); L=0
    for i in range(0,len(tr),B):
        b=tr[i:i+B]
        with torch.autocast("cuda",dtype=torch.bfloat16,enabled=bf): loss=lf(m(**bat(b)).logits.float(),torch.tensor([LAB.index(r["skill"]) for r in b]).cuda())
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.); opt.step(); sch.step(); opt.zero_grad(); L+=loss.item()
    v=pr(va).argmax(1); print("epoch",e+1,"loss",round(L/(len(tr)/B),3),"val",round(np.mean([LAB[i]==r["skill"] for i,r in zip(v,va)])*100,1),round(time.time()-t0),"s",flush=True)
for n,rs in (("old72",o),("test",te)):
    p=pr(rs); score(f"{tag} s{seed} {n}",rs,[LAB[i] for i in p.argmax(1)]); np.save(f"p_{tag}_{seed}_{n}.npy",p)
np.save(f"p_{tag}_{seed}_val.npy",pr(va)); json.dump(va,open("val.json","w"))
print("peak GPU GB",round(torch.cuda.max_memory_allocated()/2**30,2),"train rows",len(tr),"params M",round(sum(p.numel() for p in m.parameters())/1e6,1),"minutes",round((time.time()-t0)/60,1))
if seed==1 and not LIM: m.save_pretrained(f"m_{tag}"); tok.save_pretrained(f"m_{tag}")
