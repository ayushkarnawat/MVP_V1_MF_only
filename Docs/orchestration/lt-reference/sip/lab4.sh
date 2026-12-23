S=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad/sip
cd ~/sip-lab; PY=~/cr-venv/bin/python
$PY -m pip install -q --target ~/sip-lab/py pikepdf 2>&1 | tail -2; PYTHONPATH=~/sip-lab/py timeout 40 $PY $S/gen.py 2>&1 | tail -3
for b in backend b2 b3; do cp $S/test_sip_lab.py $S/test_big.py $b/tests/
 for K in 0 1 2 3; do ( cd ~/sip-lab/$b; TAG=$b K=$K N=4 MFAPI_BLOCKED=1 $PY -m pytest tests/test_sip_lab.py -q -p no:cacheprovider 2>&1 | grep -E "passed|failed|^E  " | head -4 | sed "s/^/$b $K /" ) & done; done; wait
ls out_* | wc -l
