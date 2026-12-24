# bash lab_fe.sh <kit folder>: builds dist/now, dist/split, dist/all, then dist/logos and dist/webp from the parts
K="$1"; export KIT="$1" VITE_API_BASE_URL=http://127.0.0.1:55491; export PATH=$HOME/.nvm/versions/node/v20.20.2/bin:$PATH
H=~/lt-harness; cd $H; mkdir -p dist; rm -rf fe-*
for v in now split all plogo; do cp -r base/frontend fe-$v; ln -s ~/cr6-fe/node_modules fe-$v/node_modules; done
(cd fe-split; python3 "$K/lab/h_split.py")
(cd fe-all; python3 "$K/lab/h_split.py"; ~/cr-venv/bin/python "$K/patch_fe.py") 2>&1 | grep -iE "error|assert"
b(){ (cd fe-$1; node_modules/.bin/vite build --outDir ../dist/$1 --emptyOutDir 2>&1 | grep -iE "error|built"); }
cp "$K/img/ring.png" fe-plogo/src/print/logos/ring.png
b now & b split & wait; b all & b plogo & wait
rm -rf dist/logos dist/webp; cp -r dist/now dist/logos; cp -r dist/now dist/webp
for n in unifolio-logo-light unifolio-logo-dark unifolio-ring unifolio-ring-dark; do cp "$K/img/$n.png" dist/logos/brand/; done
f=$(ls dist/webp/assets/auth-illustration-bg*.png); cp "$K/img/auth-illustration-bg.webp" "$f"
for d in now split all plogo; do ls -l dist/$d/assets/index-*.js dist/$d/assets/index-*.css | awk -v d=$d '{print d,$5,$9}'; done
# servers: 55501.. for the variants, 55506 = today's build with files kept for a year
for x in now:55501 split:55502 logos:55503 webp:55504 all:55505 plogo:55507; do nohup python3 "$K/lab/web.py" dist/${x%:*} ${x#*:} index.html > /dev/null 2>&1 & echo $! >> run/web; done
nohup python3 "$K/lab/web.py" dist/now 55506 index.html keep > /dev/null 2>&1 & echo $! >> run/web
sleep 1; for p in 55501 55502 55503 55504 55505 55506 55507; do curl -s -o /dev/null -w "$p %{http_code}  " 127.0.0.1:$p/login; done; echo
