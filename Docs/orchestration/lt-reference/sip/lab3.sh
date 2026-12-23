S=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad/sip
cd ~/sip-lab
( ~/cr-venv/bin/python -m pip install -q --target ~/sip-lab/py reportlab pypdf cryptography 2>&1 | tail -2; PYTHONPATH=~/sip-lab/py ~/cr-venv/bin/python $S/gen.py 2>&1 | tail -3 ) &
for n in 2 3; do ( ~/cr-venv/bin/python - $n <<'P'
import sys,os,subprocess
n=sys.argv[1]; b=os.path.expanduser(f"~/sip-lab/b{n}")
S="/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad/sip/proto.py"
subprocess.check_call([sys.executable,S,b])
p=b+"/app/services/dashboard/sip.py"; t=open(p).read(); assert "STOP_AFTER_MISSED = 2" in t
open(p,"w").write(t.replace("STOP_AFTER_MISSED = 2",f"STOP_AFTER_MISSED = {n}"))
if n=="3":
    g=b+"/app/services/events/generators.py"; v=open(g).read()
    for a,c in ((", 2 * every)",", 3 * every)"),(">= 2 * every:",">= 3 * every and _add_months_clamped(s.last_date, 3 * every) + timedelta(days=7) <= reference:")):
        assert a in v,a; v=v.replace(a,c)
    if "timedelta" not in v.split("def ")[0]: v=v.replace("from datetime import ","from datetime import timedelta, ",1)
    open(g,"w").write(v)
P
) & done; wait
ls pdfs | wc -l; grep -n "STOP_AFTER_MISSED =" b?/app/services/dashboard/sip.py
for b in backend b2 b3; do mkdir -p t_$b; cp $S/test_sip_lab.py $S/test_big.py t_$b/; done
ls backend/tests/conftest.py
