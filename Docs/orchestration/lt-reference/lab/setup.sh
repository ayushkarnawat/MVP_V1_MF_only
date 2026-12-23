S=/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad
bash $S/pgstart.sh 2>&1 | tail -2
cd ~/lt-harness; mkdir -p backend fe fe2; tar xf $S/be.tar -C . ; ls; (tar xf $S/fe.tar -C fe --strip-components=1; ln -sfn ~/cr6-fe/node_modules fe/node_modules) & 
cp $S/h_*.py $S/v6/*.py backend/
cd backend; export DATABASE_URL=postgresql+psycopg2://postgres@127.0.0.1:55471/lt
time ~/cr-venv/bin/python seed.py; wait; ls ../fe | head -30
