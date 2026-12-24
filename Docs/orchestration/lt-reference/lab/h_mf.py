# local stand-in for the price service: 10 years of prices, fixed delay
import json,sys,time
from datetime import date,timedelta
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
DELAY=float(sys.argv[1]); today=date.today(); data=[]
d=today-timedelta(days=1)
while d>today-timedelta(days=3650):
    if d.weekday()<5: data.append({"date":d.strftime("%d-%m-%Y"),"nav":"55.1234"})
    d-=timedelta(days=1)
B=json.dumps({"meta":{},"data":data,"status":"SUCCESS"}).encode(); N=0
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def do_GET(s):
        global N
        if s.path=='/count':
            b=str(N).encode()
        else:
            N+=1; time.sleep(DELAY); b=B
        s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
ThreadingHTTPServer(('127.0.0.1',55480),H).serve_forever()
