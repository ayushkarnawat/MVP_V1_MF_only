cp "$1"/*.py "$1"/lab_up.sh ~/lt-harness/be/; cd ~/lt-harness/be; bash lab_up.sh "$2" "$3"
for i in 1 2; do for p in 55490 55491; do curl -s -o /dev/null -w "$p %{http_code} %{time_total}s  " -H "Authorization: Bearer harness-token" 127.0.0.1:$p/household/aggregate/holdings; done; done; echo
