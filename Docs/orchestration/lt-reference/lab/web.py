# static server like Caddy: unknown path -> index.html, gzip for text
import sys,os,gzip,mimetypes
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
root,port,index=sys.argv[1],int(sys.argv[2]),sys.argv[3]
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def do_GET(s):
        p=root+s.path.split('?')[0]
        if not os.path.isfile(p): p=root+'/'+index
        b=open(p,'rb').read(); t=mimetypes.guess_type(p)[0] or 'text/html'; g=t.startswith('text') or 'javascript' in t or 'json' in t or 'svg' in t
        if g: b=gzip.compress(b,5)
        s.send_response(200); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b)))
        if g: s.send_header('Content-Encoding','gzip')
        s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
ThreadingHTTPServer(('127.0.0.1',port),H).serve_forever()
