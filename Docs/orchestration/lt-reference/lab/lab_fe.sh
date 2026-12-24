# bash lab_fe.sh <kit folder>: builds dist/now, dist/split, dist/all, then dist/logos and dist/webp from the parts
K="$1"; export KIT="$1" VITE_API_BASE_URL=http://127.0.0.1:55491; export PATH=$HOME/.nvm/versions/node/v20.20.2/bin:$PATH
H=~/lt-harness; cd $H; mkdir -p dist
if [ "$2" != servers ]; then rm -rf fe-*
for v in now split all plogo lt9 lt11; do cp -r base/frontend fe-$v; ln -s ~/cr6-fe/node_modules fe-$v/node_modules; done
(cd fe-split; python3 "$K/lab/h_split.py")
(cd fe-all; python3 "$K/lab/h_split.py"; ~/cr-venv/bin/python "$K/patch_fe.py") 2>&1 | grep -iE "error|assert"
b(){ (cd fe-$1; node_modules/.bin/vite build --outDir ../dist/$1 --emptyOutDir 2>&1 | grep -iE "error|built"); }
for f in 9 11; do (cd fe-lt$f; ~/cr-venv/bin/python "$K/lab/lab_only.py" "$K/patch_fe.py" $f > /dev/null); done
cp "$K/img/ring.png" fe-plogo/src/print/logos/ring.png
b now & b split & wait; b all & b plogo & wait; b lt9 & b lt11 & wait
rm -rf dist/logos dist/webp; cp -r dist/now dist/logos; cp -r dist/now dist/webp
for n in unifolio-logo-light unifolio-logo-dark unifolio-ring unifolio-ring-dark; do cp "$K/img/$n.png" dist/logos/brand/; done
f=$(ls dist/webp/assets/auth-illustration-bg*.png); cp "$K/img/auth-illustration-bg.webp" "$f"
for d in now split all plogo; do ls -l dist/$d/assets/index-*.js dist/$d/assets/index-*.css | awk -v d=$d '{print d,$5,$9}'; done
fi
# HTTP/2 servers: 55501.. for the variants, 55506 = today's build with files kept for a year
[ -f run/web ] && kill $(cat run/web) 2>/dev/null; [ -f run/cert.pem ] || openssl req -x509 -newkey rsa:2048 -nodes -keyout run/key.pem -out run/cert.pem -days 30 -subj /CN=127.0.0.1 -addext subjectAltName=IP:127.0.0.1 2>/dev/null
setsid nohup node "$K/lab/web2.mjs" run 55501=dist/now 55502=dist/split 55503=dist/logos 55504=dist/webp 55505=dist/all 55506=dist/now,keep 55507=dist/plogo 55508=dist/lt9 55509=dist/lt11 > run/web.log 2>&1 & echo $! > run/web
sleep 1; for p in 55501 55502 55503 55504 55505 55506 55507 55508 55509; do curl -sk -o /dev/null -w "$p %{http_code} h%{http_version}  " https://127.0.0.1:$p/login; done; echo; cat run/web.log
