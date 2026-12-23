import subprocess,os,time,signal,urllib.request
def start(kind):
    port={'now':'55490','after':'55491'}[kind]; app={'now':'h_oapp:app','after':'h_after2:app'}[kind]; d={'now':'backend','after':'backend2'}[kind]
    subprocess.run(['pkill','-f','--',f'port {port} --log'],check=False); time.sleep(1.5)
    e=dict(os.environ,DATABASE_URL='postgresql+psycopg2://postgres@127.0.0.1:55471/lt')
    subprocess.Popen([os.path.expanduser('~/cr-venv/bin/uvicorn'),app,'--port',port,'--log-level','warning'],cwd=os.path.expanduser('~/lt-harness/'+d),env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    for _ in range(100):
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/health'); return
        except Exception: time.sleep(.2)
