set -e
H=$HOME/lt-harness; mkdir -p $H
B=$HOME/pg16/x/pgserver/pginstall/bin
if [ ! -d $H/data ]; then $B/initdb -D $H/data -U postgres -A trust -E UTF8 >/dev/null; fi
$B/pg_ctl -D $H/data -o "-p 55471 -k /tmp -c listen_addresses=127.0.0.1 -c shared_buffers=256MB" -l $H/log.txt -w start || true
$B/psql -h 127.0.0.1 -p 55471 -U postgres -c "select version()" -t
$B/psql -h 127.0.0.1 -p 55471 -U postgres -c "create database lt" || true
ls $B/../share/postgresql/extension | grep -c trgm || true
