# static server like our Caddy: unknown path -> index.html, gzip for text, ETag; "keep" as 4th word = files under /assets are kept for a year
import sys, os, gzip, mimetypes, hashlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
root, port, index = sys.argv[1], int(sys.argv[2]), sys.argv[3]; KEEP = len(sys.argv) > 4; MEM = {}
def load(p):
    if p not in MEM:
        b = open(p, "rb").read(); t = mimetypes.guess_type(p)[0] or "text/html"; g = t.startswith("text") or "javascript" in t or "json" in t or "svg" in t
        MEM[p] = (gzip.compress(b, 5) if g else b, t, g, '"' + hashlib.md5(b).hexdigest() + '"')
    return MEM[p]
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def do_GET(s):
        u = s.path.split("?")[0]; p = root + u; hit = os.path.isfile(p)
        b, t, g, tag = load(p if hit else root + "/" + index)
        same = s.headers.get("If-None-Match") == tag
        s.send_response(304 if same else 200); s.send_header("ETag", tag)
        if u.startswith("/assets/"):
            if KEEP: s.send_header("Cache-Control", "public, max-age=31536000, immutable")
        else: s.send_header("Cache-Control", "no-cache")
        if same: s.end_headers(); return
        s.send_header("Content-Type", t); s.send_header("Content-Length", str(len(b)))
        if g: s.send_header("Content-Encoding", "gzip")
        s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
