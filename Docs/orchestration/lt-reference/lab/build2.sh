S=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad
export PATH=$HOME/.nvm/versions/node/v20.20.2/bin:$PATH; cd ~/lt-harness
rm -rf fe2; mkdir fe2; tar xf $S/fe.tar -C fe2 --strip-components=1; ln -s ~/cr6-fe/node_modules fe2/node_modules; cd fe2
python3 $S/h_split.py; ~/cr-venv/bin/python $S/v6/patch_fe.py || exit 1
mkdir -p src/admin/features/speed; cp $S/v6/speed/PageSpeedPage.tsx src/admin/features/speed/
python3 - <<'P'
p='src/admin/AdminApp.tsx'; s=open(p).read(); s=s.replace('import { SystemPage }','import { PageSpeedPage } from "./features/speed/PageSpeedPage";\nimport { SystemPage }',1).replace('<Route path="system"','<Route path="speed" element={<PageSpeedPage />} />\n        <Route path="system"',1); open(p,'w').write(s)
p='src/admin/lib/adminNav.ts'; s=open(p).read(); s=s.replace('  { id: "system",','  { id: "speed", label: "Page speed", route: "/admin/speed", icon: "Gauge", permission: "system.view" },\n  { id: "system",',1); open(p,'w').write(s)
p='src/admin/shell/AdminSidebar.tsx'; s=open(p).read(); s=s.replace('  system: (','  speed: (\n    <>\n      <path d="M4 18a8 8 0 1 1 16 0" />\n      <path d="M12 18l4-6" />\n    </>\n  ),\n  system: (',1); open(p,'w').write(s)
P
node_modules/.bin/tsc --noEmit -p tsconfig.app.json 2>&1 | grep -v "\.test\." | head -12 &
(VITE_API_BASE_URL=http://127.0.0.1:55491 node_modules/.bin/vite build --outDir ../dist-fe2 --emptyOutDir 2>&1 | grep -iE "error|built" ) &
(node_modules/.bin/vite build --config vite.admin.config.ts --outDir ../dist-admin2 --emptyOutDir 2>&1 | grep -iE "error|built") &
wait; for d in dist-fe dist-fe2; do ls -l ~/lt-harness/$d/assets/index-*.js | awk '{print $5,$9}'; done
