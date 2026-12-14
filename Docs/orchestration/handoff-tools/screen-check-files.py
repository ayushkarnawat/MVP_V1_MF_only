import glob,os,shutil,subprocess,sys
O='/tmp/claude-1000/fid/out'; M='/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/mf-mockups'
CMP='/home/delladiti/cr6-fe-fe-fid/fidelity/compare.py'
for dest,sets in (('/mnt/c/Users/Dell/ag-cases-tax',['A','AM']),):
    for s in sets:
        d=f'{dest}/Docs/orchestration/screen-check/{s}'; os.makedirs(d,exist_ok=True); n=0
        for b in sorted(glob.glob(f'{O}/{s}/*.light.1440x810.png')):
            k=os.path.basename(b)[:2]
            ref=[p for p in glob.glob(f'{M}/{s}/{k}-*.png') if not p.endswith('.dark.png')]
            if not ref: continue
            r=subprocess.run([os.path.expanduser('~/cr-venv/bin/python'),CMP,O,M,'--case',f'{s}/{k}'],capture_output=True,text=True,timeout=120)
            shutil.copy(ref[0],f'{d}/{k}.reference.png'); shutil.copy(b,f'{d}/{k}.built.png'); open(f'{d}/{k}.txt','w').write(r.stdout[:40000]); n+=1
        print(s,n,'screens')
