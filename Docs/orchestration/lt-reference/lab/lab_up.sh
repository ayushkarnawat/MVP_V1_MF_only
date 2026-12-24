# bash lab_up.sh "<switches A>" "<switches B>"  -> A on 55490, B on 55491
H=~/lt-harness; cd $H/be; export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt
export ALLOWED_ORIGINS=$(for p in 55495 55496 55501 55502 55503 55504 55505 55506 55507 55508 55509; do printf "http://127.0.0.1:$p,https://127.0.0.1:$p,"; done | sed "s/,$//")
[ -f $H/run/servers ] && kill $(cat $H/run/servers) 2>/dev/null; sleep 1; : > $H/run/servers
curl -s -o /dev/null 127.0.0.1:55480/count || { setsid nohup ~/cr-venv/bin/python h_mf.py ${DELAY:-0.35} >/dev/null 2>&1 & echo $! > $H/run/mf; }
LAB="$1" setsid nohup ~/cr-venv/bin/uvicorn h_lab:app --port 55490 --log-level warning >$H/run/a.log 2>&1 & echo $! >> $H/run/servers
LAB="$2" setsid nohup ~/cr-venv/bin/uvicorn h_lab:app --port 55491 --log-level warning >$H/run/b.log 2>&1 & echo $! >> $H/run/servers
for p in 55490 55491; do for i in $(seq 90); do curl -s -o /dev/null 127.0.0.1:$p/health && break; grep -q "Error" $H/run/a.log $H/run/b.log && { tail -2 $H/run/a.log $H/run/b.log; exit 1; }; sleep .4; done; curl -s -o /dev/null -w "$p %{http_code} " 127.0.0.1:$p/health; done; echo
