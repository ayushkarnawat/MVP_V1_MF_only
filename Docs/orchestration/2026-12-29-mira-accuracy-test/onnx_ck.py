# shrink the trained checker for a server without a graphics chip, then re-score it: python onnx_ck.py <m_tag>
import sys,os,time,torch,numpy as np
from common import *
from transformers import AutoTokenizer,AutoModelForSequenceClassification
d=sys.argv[1]; tok=AutoTokenizer.from_pretrained(d); f=d+"/m.onnx"; q=d+"/m.int8.onnx"
if not os.path.exists(q):
    m=AutoModelForSequenceClassification.from_pretrained(d,dtype=torch.float32,use_kernels=False,attn_implementation="eager").eval(); x=tok(["query"],return_tensors="pt")
    torch.onnx.export(m,(x["input_ids"],x["attention_mask"]),f,input_names=["input_ids","attention_mask"],output_names=["logits"],dynamic_axes={"input_ids":{0:"b",1:"s"},"attention_mask":{0:"b",1:"s"},"logits":{0:"b"}},opset_version=17,dynamo=False); del m
    from onnxruntime.quantization import quantize_dynamic,QuantType; quantize_dynamic(f,q,weight_type=QuantType.QInt8,per_channel=True); os.remove(f)
import onnxruntime as ort
o=ort.SessionOptions(); o.intra_op_num_threads=1; s=ort.InferenceSession(q,o,providers=["CPUExecutionProvider"]); print("file MB",round(os.path.getsize(q)/2**20))
for n,R in (("old72",old72()),("test",jl("test.jsonl"))):
    P=[];T=[]
    for r in R:
        t=time.perf_counter(); x=tok([r["q"]],return_tensors="np",truncation=True,max_length=80); l=s.run(None,{"input_ids":x["input_ids"].astype("int64"),"attention_mask":x["attention_mask"].astype("int64")})[0][0]; T.append(time.perf_counter()-t); e=np.exp(l-l.max()); P.append(e/e.sum())
    P=np.array(P); score(d+" int8 "+n,R,[LAB[i] for i in P.argmax(1)]); np.save(f"p_int8_{d}_{n}.npy",P); T.sort(); print("  ms on one thread: middle",round(T[len(T)//2]*1000),"slowest 5%",round(T[int(len(T)*.95)]*1000))
