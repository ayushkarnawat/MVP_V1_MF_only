import sys,time; sys.path.insert(0,'C:/Users/Dell/lanes/unifolio-lt-int/backend/scripts'); import export_look_gate as g
from concurrent.futures import ProcessPoolExecutor
def cap(k): g.capture(f'report_{k}.pdf',f'gate_{k}'); return k
if __name__=='__main__':
    t=time.time()
    with ProcessPoolExecutor(2) as p: list(p.map(cap,['now','f5']))
    print(f'pages drawn {time.time()-t:.0f} s',flush=True); r=g.compare('gate_now','gate_f5'); m=g._manifest('gate_f5'); print('passed',r.passed,len(r.failures),r.failures[:14],m['page_count'],f'{time.time()-t:.0f} s')
