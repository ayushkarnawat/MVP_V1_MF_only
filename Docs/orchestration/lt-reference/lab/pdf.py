# the app's own print page: heavy lists today and with the simpler lists
import re,sys,os
src=open(os.path.expanduser('~/lt-harness/h_real2.py')).read(); kind=sys.argv[2]; which=sys.argv[3]
src=src.replace('async def main',("CSS={'x':CSS['logo 400 px']}" if kind=='logo' else "CSS={'x':''}")+'\nasync def main',1)
src=src.replace("(['overlap-common-holdings'],)","(['%s'],)"%which)
FUNDS="Aravalli Large Cap,Nilgiri Flexi Cap,Konkan Mid Cap,Vindhya Small Cap,Sahyadri ELSS Tax Saver,Malabar Focused,Coral Balanced Advantage,Satpura Multi Cap,Deccan Value,Aravalli Mid Cap,Nilgiri Large Cap,Konkan Flexi Cap,Vindhya Multi Cap,Sahyadri Focused,Malabar Large Cap,Coral Small Cap,Satpura Contra,Deccan Flexi Cap,Aravalli Value,Nilgiri Small Cap".split(',')
src=src.replace("scheme_name=f'Invented Fund {(i+k)%20} - Direct Plan - Growth'","scheme_name=FUNDS[(i+k)%20]+' Fund - Direct Plan - Growth'")
if kind=='after': src=src.replace('55495/print','55496/print').replace('127.0.0.1:55490/**','127.0.0.1:55491/**')
src=src.replace("open(f'/tmp/p_{ids[0]}_{n.replace(\" \",\"_\")}.pdf','wb')","open(OUTP,'wb')")
sys.argv=['x',sys.argv[1]]; OUTP=f'/tmp/lab_{kind}_{which}.pdf'
exec(compile(src,'h_real2','exec'))
