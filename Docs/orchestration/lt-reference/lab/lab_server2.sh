# LT-4 rebuild pairs, then LT-6 history page with one missing price; results in ~/lt-harness/run/server2.txt
H=~/lt-harness; R=$H/run/server2.txt; : > $R; P=~/cr-venv/bin/python; cp "$1"/lab_rebuild.py "$1"/lab_history.py "$1"/lab_up.sh $H/be/; cd $H/be
export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt
until grep -q DONE $H/run/round.txt; do sleep 2; done; kill $(cat $H/run/servers) 2>/dev/null
echo "today $(LAB= $P lab_rebuild.py $H/run/j_today.json 2>&1 | tail -1) s" >> $R
for i in 1 2 3 4 5 6 7 8 9 10; do
  a=$(LAB=1,2 $P lab_rebuild.py $H/run/j_a$i.json 2>&1 | tail -1); b=$(LAB=1,2,4 $P lab_rebuild.py $H/run/j_b$i.json 2>&1 | tail -1); echo "pair $i LT-1+2 $a s, +LT-4 $b s" >> $R
done
echo "today again $(LAB= $P lab_rebuild.py $H/run/j_today2.json 2>&1 | tail -1) s" >> $R
bash lab_up.sh "1,2" "1,2,6" >> $R; $P lab_history.py >> $R 2>&1; echo DONE >> $R
