import json,glob,os
R=os.path.expanduser("~/sip-lab/")
for f in sorted(glob.glob(R+"out_b3_*.json")):
    n=os.path.basename(f)[7:-5]; o={t:json.load(open(R+f"out_{t}_{n}.json")) for t in ("backend","b2","b3")}
    print("##",n)
    for t in o: print("  ",t,[(s[1],s[2],s[3],s[4]) for s in o[t]["sips"]],"| dec",o[t]["dec"],"| J",o[t]["journal_stopped"])
