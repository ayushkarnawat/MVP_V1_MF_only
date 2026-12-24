import re,sys
from collections import Counter
sys.path.insert(0,'.')
FUNDS="Aravalli Large Cap,Nilgiri Flexi Cap,Konkan Mid Cap,Vindhya Small Cap,Sahyadri ELSS Tax Saver,Malabar Focused,Coral Balanced Advantage,Satpura Multi Cap,Deccan Value,Aravalli Mid Cap,Nilgiri Large Cap,Konkan Flexi Cap,Vindhya Multi Cap,Sahyadri Focused,Malabar Large Cap,Coral Small Cap,Satpura Contra,Deccan Flexi Cap,Aravalli Value,Nilgiri Small Cap".split(',')
for s in ('holdings-top-by-fund','holdings-all-stocks','overlap-common-holdings','overlap-top-pairs'):
    r={}
    for k in ('old','new'):
        t=open(f'four_{k}_{s}.txt',encoding='utf8').read(); t=re.sub(r'\s+',' ',t)
        r[k]=dict(pct=Counter(re.findall(r'\d+(?:\.\d+)?%',t)),stock=Counter(re.findall(r'Invented Company \d+',t)),fund=Counter(f for f in FUNDS for _ in re.findall(re.escape(f)+' Fund',t)),full=Counter(re.findall(r'(?:Regular Plan - Growth|Direct Plan - IDCW)',t)),note=len(re.findall('Direct Plan - Growth',t)),note_txt=re.findall(r'[^.%]*Direct Plan - Growth[^.]*\.',t)[-1:])
    print(s,{x:'same' if r['old'][x]==r['new'][x] else ('missing',list((r['old'][x]-r['new'][x]).items())[:6],'extra',list((r['new'][x]-r['old'][x]).items())[:6]) for x in ('pct','stock','fund','full')},'n%',sum(r['new']['pct'].values()),r['old']['note'],'->',r['new']['note'],r['new']['note_txt'] if r['new']['note']<3 else '')
