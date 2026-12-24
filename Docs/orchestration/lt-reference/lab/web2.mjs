// static HTTP/2 server like our Caddy: node web2.mjs <cert folder> <port>=<dist folder>[,keep] ...
import http2 from "node:http2"; import fs from "node:fs"; import path from "node:path"; import zlib from "node:zlib"; import crypto from "node:crypto";
const [dir, ...sites] = process.argv.slice(2);
const TYPE = { ".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp", ".woff2": "font/woff2", ".json": "application/json" };
for (const site of sites) {
  const [port, spec] = site.split("="); const [root, keep] = spec.split(","); const mem = new Map(); let n200 = 0, n304 = 0;
  const load = f => { if (!mem.has(f)) { const raw = fs.readFileSync(f), ext = path.extname(f), gz = [".js", ".css", ".html", ".svg", ".json"].includes(ext); mem.set(f, { body: gz ? zlib.gzipSync(raw, { level: 5 }) : raw, gz, type: TYPE[ext] ?? "application/octet-stream", tag: `"${crypto.createHash("md5").update(raw).digest("hex")}"` }); } return mem.get(f); };
  http2.createSecureServer({ key: fs.readFileSync(`${dir}/key.pem`), cert: fs.readFileSync(`${dir}/cert.pem`), allowHTTP1: true }, (q, s) => {
    if (q.url === "/__count") { s.writeHead(200); s.end(`${n200} ${n304}`); n200 = n304 = 0; return; }
    const u = q.url.split("?")[0], asset = u.startsWith("/assets/"), f = path.join(root, u), hit = fs.existsSync(f) && fs.statSync(f).isFile(), x = load(hit ? f : path.join(root, "index.html"));
    const h = { etag: x.tag, "content-type": x.type }; if (x.gz) h["content-encoding"] = "gzip"; if (!asset) h["cache-control"] = "no-cache"; else if (keep) h["cache-control"] = "public, max-age=31536000, immutable";
    if (q.headers["if-none-match"] === x.tag) { n304++; s.writeHead(304, h); s.end(); return; }
    n200++; s.writeHead(200, h); s.end(x.body);
  }).listen(Number(port), "127.0.0.1");
}
