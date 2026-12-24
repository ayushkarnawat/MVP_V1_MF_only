# the server fixes, one after the other; results in ~/lt-harness/run/round.txt
W="$1"; H=~/lt-harness; R=$H/run/round.txt; : > $R; export MEASURE_TOKEN=harness-token; P=~/cr-venv/bin/python
cp "$W"/*.py "$W"/lab_up.sh $H/be/; cp "$W/../../../../backend/scripts/measure_pages.py" $H/be/scripts/ 2>/dev/null || cp /mnt/c/Users/Dell/lanes/unifolio-lt-c1/backend/scripts/measure_pages.py $H/be/scripts/
cd $H/be; C="curl -s 127.0.0.1:55490/lab/cold 127.0.0.1:55491/lab/cold"
m(){ echo "## $1" >> $R; shift; $P scripts/measure_pages.py --base http://127.0.0.1:55490 --base-b http://127.0.0.1:55491 --same --out $H/run/m.json "$@" >> $R 2>&1; $P -c "
import json
for k,v in json.load(open('$H/run/m.json'))['pages'].items():
    for d in v['differences'][:3]: print('   diff',k,d['address'],d['paths'][:4])" >> $R; }
MAIN=overview,portfolio,analytics,home,history,explore-fund,gold,real-estate,tax
bash lab_up.sh "" "2" >> $R; m "LT-2 alone, repeat visit" --pages $MAIN --repeat 10
bash lab_up.sh "" "1" >> $R; m "LT-1 alone, first visit" --pages overview,portfolio,home --repeat 10 --cold-cmd "$C"
bash lab_up.sh "2" "1,2" >> $R; m "LT-1 on top of LT-2, first visit" --pages overview,portfolio,home --repeat 10 --cold-cmd "$C"
bash lab_up.sh "" "1,2,4,5,6" >> $R; m "All together, first visit" --pages $MAIN --repeat 10 --cold-cmd "$C"
$P lab_family.py >> $R 2>&1; COLD=1 $P lab_family.py >> $R 2>&1
echo DONE >> $R
