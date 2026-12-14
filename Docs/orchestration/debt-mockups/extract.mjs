// Extract every mockup state of the debt funds plan (a copy of mf-mockups/extract.mjs; the MF script is untouched) into standalone files.
// Usage (from Docs/orchestration/mf-mockups, with jsdom resolvable, e.g. NODE_PATH=<checkout>/frontend/node_modules):
//   node extract.mjs ../2026-11-26-mf-new-features-plan.html .
// Writes <out>/<setkey>/<NN>-<slug>.html (one state, light theme, 1440 px, plan CSS inlined),
// <out>/<setkey>/<NN>-<slug>.dark.html, and <out>/manifest.json (set, state index, label, caption, route).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
const require = createRequire(import.meta.url);
const { JSDOM } = require("jsdom");
const [,, planPath, outDir = "."] = process.argv;
const html = readFileSync(planPath, "utf8");
const endScript = html.lastIndexOf("</script>");
const at = html.lastIndexOf("})();", endScript);
if (at < 0) throw new Error("plan script end not found");
const hooked = html.slice(0, at) + "\nwindow.__MF={SETS:SETS,URL:URL};" + html.slice(at);
const dom = new JSDOM(hooked, { runScripts: "dangerously", pretendToBeVisual: true, url: "https://plan.local/" });
const mf = dom.window.__MF;
if (!mf) throw new Error("hook did not run (script error?)");
const css = [...html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map(m => m[1]).join("\n");
const fonts = (html.match(/<link rel="stylesheet" href="[^"]*fonts[^"]*">/g) || []).join("\n");
const slug = s => s.toLowerCase().replace(/&amp;/g, "and").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 48);
const wrap = (body, dark, title) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1440"><title>${title}</title>${fonts}<style>${css}\nbody{margin:0;background:#E9E9E9}</style></head><body>${body.replace('<div class="app">', '<div class="app' + (dark ? ' dk' : '') + '">')}</body></html>`;
const manifest = [];
for (const [key, [title, states]] of Object.entries(mf.SETS)) {
  mkdirSync(join(outDir, key), { recursive: true });
  states.forEach((st, i) => {
    const nn = String(i + 1).padStart(2, "0");
    const base = `${nn}-${slug(st.s)}`;
    const body = st.h;
    writeFileSync(join(outDir, key, base + ".html"), wrap(body, false, `${title}: ${st.s}`));
    writeFileSync(join(outDir, key, base + ".dark.html"), wrap(body, true, `${title}: ${st.s} (dark)`));
    manifest.push({ set: key, setTitle: title, state: i + 1, label: st.s, caption: st.c, route: st.u || mf.URL[key] || "", file: `${key}/${base}.html`, bytes: body.length });
  });
}
writeFileSync(join(outDir, "manifest.json"), JSON.stringify(manifest, null, 1));
console.log(`${manifest.length} states in ${new Set(manifest.map(m => m.set)).size} sets`);
