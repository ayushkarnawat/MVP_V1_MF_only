S=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad
cd ~/lt-harness; cp $S/v6/web.py .; cp $S/h_*.py backend/; P=$HOME/cr-venv/bin; export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt
export ALLOWED_ORIGINS=http://127.0.0.1:55495,http://127.0.0.1:55496
(cd backend; setsid nohup $P/python h_mf.py 0.35 >/dev/null 2>&1 & echo $! > ~/lt-harness/pids
 setsid nohup $P/uvicorn h_oapp:app --port 55490 --log-level warning >~/lt-harness/be1.log 2>&1 & echo $! >> ~/lt-harness/pids)
(cd backend2; setsid nohup $P/uvicorn h_after2:app --port 55491 --log-level warning >~/lt-harness/be2.log 2>&1 & echo $! >> ~/lt-harness/pids)
setsid nohup $P/python web.py dist-fe 55495 index.html >/dev/null 2>&1 & echo $! >> pids
setsid nohup $P/python web.py dist-fe2 55496 index.html >/dev/null 2>&1 & echo $! >> pids
setsid nohup $P/python web.py dist-admin2 55497 admin.html >/dev/null 2>&1 & echo $! >> pids
for i in $(seq 40); do curl -s -o /dev/null http://127.0.0.1:55490/health && curl -s -o /dev/null http://127.0.0.1:55491/health && break; sleep .5; done
cat pids | tr '\n' ' '; curl -s -H 'Authorization: Bearer harness-token' http://127.0.0.1:55491/household/aggregate/portfolio-summary | head -c 700; tail -3 be1.log be2.log
