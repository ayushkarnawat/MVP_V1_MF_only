export NVM_DIR=$HOME/.nvm; . $NVM_DIR/nvm.sh >/dev/null 2>&1; nvm use 20 >/dev/null
rm -rf ~/qa-fe-run; mkdir -p ~/qa-fe-run
cp -r /mnt/c/Users/Dell/AppData/Local/Temp/qa-fe/frontend ~/qa-fe-run/frontend
cd ~/qa-fe-run/frontend; rm -rf node_modules; ln -s ~/cr-run-1/frontend/node_modules node_modules
diff -q package-lock.json ~/cr-run-1/frontend/package-lock.json && echo LOCK_SAME || echo LOCK_DIFF
timeout 1500 npx vitest run src/features/explore src/features/mutual-funds/whatif src/features/assets-shared src/features/real-estate 2>&1 | tail -40
