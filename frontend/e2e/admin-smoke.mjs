#!/usr/bin/env node
// Admin smoke test in a real headless Chromium (fix/admin-rc7).
//
// Serves the BUILT admin bundle (vite build --config vite.admin.config.ts -> dist-admin) and answers
// every /admin/api call with the real wire samples in src/admin/fixtures/wire (dumped from the real
// FastAPI routes by backend/scripts/dump_wire_samples.py). Then, at each width, it opens every page an
// Owner sees in the side menu and checks: the side menu is on screen and lists the expected items, the
// page draws its heading, no console error or uncaught exception, no "undefined" / "NaN" / "[object
// Object]" text. It also drives the top search, the Owner's setting change and the Vault consent path.
//
// No npm dependencies: Node 22+ (global WebSocket) drives Chromium over the DevTools protocol.
//   node e2e/admin-smoke.mjs --dist <dist-admin folder> [--out <screenshot folder>] [--chrome <chrome binary>]
// Chromium: --chrome, else CHROME_PATH, else the newest Playwright Chromium in ms-playwright.
// Exit code 0 = every check passed; 1 = at least one failure (all failures are printed).
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { homedir, tmpdir } from "node:os";
import { dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const WIRE = resolve(HERE, "../src/admin/fixtures/wire");

function arg(name, fallback) {
  const at = process.argv.indexOf(`--${name}`);
  return at > 0 ? process.argv[at + 1] : fallback;
}
const DIST = resolve(arg("dist", resolve(HERE, "../dist-admin")));
const OUT = arg("out", null);
const WIDTHS = (arg("widths", "1280x720,1920x1080,1024x768")).split(",").map((s) => s.split("x").map(Number));
// --blocklist <file>: an ad-blocker cosmetic list (EasyList's easylist_general_hide.txt format, "##selector"
// lines). Each plain selector is applied as `display:none !important`, the way uBlock Origin, AdBlock Plus
// and Brave Shields hide page elements. This is the condition that hid the side menu for the owner: the
// admin's classes used to start with "ad-", and EasyList hides .ad-sidebar, .ad-main, .ad-content, .ad-card,
// .ad-btn, .ad-table, .ad-hint and .ad-ban on every site.
const BLOCKLIST = arg("blocklist", null);
function blockerCss() {
  if (!BLOCKLIST) return "";
  return readFileSync(BLOCKLIST, "utf8").replace(/^\uFEFF/, "").split(/\r?\n/)
    .filter((line) => /^##[^#]/.test(line) && !/:-abp-|:has-text|:xpath|:upward|:remove|:style|:matches-|:min-text/.test(line))
    .map((line) => `${line.slice(2)}{display:none!important}`).join("\n");
}
const BLOCKER_CSS = blockerCss();

function findChrome() {
  const given = arg("chrome", process.env.CHROME_PATH);
  if (given) return given;
  const roots = [join(process.env.LOCALAPPDATA ?? "", "ms-playwright"), join(homedir(), ".cache", "ms-playwright")];
  for (const root of roots) {
    if (!existsSync(root)) continue;
    const dirs = readdirSync(root).filter((d) => /^chromium-\d+$/.test(d)).sort().reverse();
    for (const dir of dirs) {
      for (const rel of ["chrome-win64/chrome.exe", "chrome-win/chrome.exe", "chrome-linux64/chrome", "chrome-linux/chrome"]) {
        const path = join(root, dir, rel);
        if (existsSync(path)) return path;
      }
    }
  }
  throw new Error("No Chromium found: pass --chrome or set CHROME_PATH");
}

const wire = (name) => JSON.parse(readFileSync(join(WIRE, `${name}.json`), "utf8"));

// ---- mock admin API -------------------------------------------------------------------------------
const posts = [];
function api(method, url, body) {
  const path = url.pathname.replace(/^\/admin\/api/, "");
  if (method === "POST") {
    posts.push({ path, body });
    if (path === "/settings") return [201, { id: 901 }];
    const content = path.match(/^\/content\/([^/]+)\/(approve|publish)$/);
    if (content) {
      const row = wire("admin_content_consent").find((r) => r.id === content[1]);
      if (!row) return [404, { detail: "Content not found" }];
      return content[2] === "approve"
        ? [200, { ...row, status: "approved", approved_by: wire("admin_me").id, effective_label: "4 Dec 2026", version_label: "v1 approved" }]
        : [200, { ...row, status: "published", approved_by: wire("admin_me").id, published_at: "2026-12-04T12:00:00Z", version_label: "v1", accepted_label: "0" }];
    }
    if (path === "/content/seed") return [200, { created: [] }];
    if (path === "/session/extend") return [200, wire("admin_me")];
    if (path === "/tax-rules/2026-27/1/change") return [201, { tax_year: "2026-27", version_no: 2, version_label: "v2026.2" }];
    return [204, null];
  }
  const table = {
    "/me": "admin_me", "/today": "admin_today", "/jobs": "admin_jobs", "/sources": "admin_sources_all",
    "/system": "admin_system", "/mf-central": "admin_mf_central", "/settings": "admin_settings",
    "/reference/escalation": "admin_reference_escalation", "/reference/exit_loads": "admin_reference_exit_loads",
    "/reference/sebi_registers": "admin_reference_sebi_registers", "/reference/arn_cache": "admin_reference_arn_cache",
    "/reference/classes_changed": "classes_changed", "/reference/class_overrides": "class_overrides",
    "/results": "admin_results", "/quality": "admin_quality", "/quality/queue": "admin_quality_queue",
    "/privacy": "admin_privacy", "/email/tiles": "admin_email_tiles", "/email/log": "admin_email_log",
    "/flags": "admin_flags", "/admins": "admin_admins", "/audit": "admin_audit",
    "/tax-rules/page": "admin_tax_rules_page",
  };
  if (table[path]) return [200, wire(table[path])];
  if (path === "/search") {
    const q = (url.searchParams.get("q") ?? "").toLowerCase();
    return [200, q.length >= 2 && "asha rao 0001".includes(q) ? wire("admin_search_users") : []];
  }
  if (path === "/content") return [200, url.searchParams.get("kind") === "consent" ? wire("admin_content_consent") : []];
  if (/^\/settings\/[^/]+\/history$/.test(path)) return [200, wire("admin_setting_history_score_visible")];
  if (/^\/users\/[^/]+$/.test(path)) return [200, wire("admin_user_account")];
  if (path === "/email/suppressions") return [200, []];
  // sv2-rc4: Scorer V2 review page (no wire sample for it yet): an empty held list, the page's calm state.
  if (path === "/scorer-v2/held") return [200, { as_of: "2026-11-30", rows: [] }];
  if (path === "/audit/verify") return [200, { ok: true, checked: 16, first_bad_id: null }];
  return [599, { detail: `unmocked ${method} ${path}` }];
}

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2" };
const unmocked = new Set();
const server = createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");
  if (url.pathname.startsWith("/admin/api/")) {
    let raw = "";
    req.on("data", (chunk) => { raw += chunk; });
    req.on("end", () => {
      let body = null;
      try { body = raw ? JSON.parse(raw) : null; } catch { body = raw; }
      const [status, payload] = api(req.method, url, body);
      if (status === 599) unmocked.add(`${req.method} ${url.pathname}`);
      res.writeHead(status === 599 ? 404 : status, { "Content-Type": "application/json" });
      res.end(payload === null ? "" : JSON.stringify(payload));
    });
    return;
  }
  // The real host serves the SPA's admin.html for every /admin/... page.
  let file = join(DIST, url.pathname);
  if (!url.pathname.startsWith("/assets/") || !existsSync(file)) file = join(DIST, "admin.html");
  res.writeHead(200, { "Content-Type": TYPES[extname(file)] ?? "application/octet-stream" });
  res.end(readFileSync(file));
});

// ---- tiny DevTools client ------------------------------------------------------------------------
async function launch() {
  const profile = mkdtempSync(join(tmpdir(), "admin-smoke-"));
  // --no-sandbox: Chromium's process sandbox cannot start inside some locked-down shells (the GPU process
  // dies and the browser quits). The browser only ever loads this script's own local mock server.
  const proc = spawn(findChrome(), ["--headless=new", "--no-sandbox", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
    "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--hide-scrollbars", "--disable-background-networking",
    "--disable-sync", "--disable-component-update", "--disable-extensions", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  proc.on("exit", (code) => { if (code !== null && code !== 0) console.error(`Chromium exited with ${code}`); });
  const wsUrl = await new Promise((ok, fail) => {
    let text = "";
    proc.stderr.on("data", (chunk) => {
      text += chunk;
      const m = text.match(/DevTools listening on (ws:\/\/\S+)/);
      if (m) ok(m[1]);
    });
    proc.on("exit", (code) => fail(new Error(`Chromium exited (${code}): ${text}`)));
  });
  const ws = new WebSocket(wsUrl);
  await new Promise((ok) => ws.addEventListener("open", ok, { once: true }));
  let next = 0;
  const waiting = new Map();
  const listeners = [];
  ws.addEventListener("message", (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id && waiting.has(msg.id)) {
      const { ok, fail } = waiting.get(msg.id);
      waiting.delete(msg.id);
      if (msg.error) fail(new Error(msg.error.message)); else ok(msg.result);
    } else if (msg.method) {
      for (const fn of listeners) fn(msg);
    }
  });
  const send = (method, params = {}, sessionId) => new Promise((ok, fail) => {
    const id = ++next;
    waiting.set(id, { ok, fail });
    ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });
  return { proc, send, listeners, close: () => { ws.close(); proc.kill(); } };
}

const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

async function openPage(browser, width, height) {
  const { targetId } = await browser.send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await browser.send("Target.attachToTarget", { targetId, flatten: true });
  const s = (method, params) => browser.send(method, params, sessionId);
  const errors = [];
  browser.listeners.push((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === "Runtime.exceptionThrown") errors.push(`exception: ${msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text}`);
    if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") {
      errors.push(`console.error: ${msg.params.args.map((a) => a.value ?? a.description ?? "").join(" ")}`);
    }
    if (msg.method === "Log.entryAdded" && msg.params.entry.level === "error") {
      errors.push(`log: ${msg.params.entry.text} ${msg.params.entry.url ?? ""}`);
    }
  });
  await s("Page.enable");
  await s("Runtime.enable");
  await s("Log.enable");
  await s("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  if (BLOCKER_CSS) {
    await s("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
      const add = () => { const st = document.createElement('style'); st.id = 'smoke-blocklist';
        st.textContent = ${JSON.stringify(BLOCKER_CSS)}; (document.head || document.documentElement).appendChild(st); };
      if (document.documentElement) add(); else document.addEventListener('DOMContentLoaded', add);
    })()` });
  }
  const evaluate = async (expression) => {
    const r = await s("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  const waitFor = async (expression, timeout = 8000) => {
    const end = Date.now() + timeout;
    while (Date.now() < end) {
      if (await evaluate(expression).catch(() => false)) return true;
      await sleep(100);
    }
    return false;
  };
  const shot = async (name) => {
    if (!OUT) return;
    const { data } = await s("Page.captureScreenshot", { format: "png" });
    writeFileSync(join(OUT, `${name}.png`), Buffer.from(data, "base64"));
  };
  return { s, errors, evaluate, waitFor, shot, close: () => browser.send("Target.closeTarget", { targetId }) };
}

// ---- checks --------------------------------------------------------------------------------------
// What an Owner (wire admin_me: every permission, mfcentral on) must see in the side menu.
const OWNER_NAV = ["Today", "Jobs & schedules", "Stored results", "Imports & data quality", "Source checks",
  "Rules & settings", "Tax rules", "Reference data", "Feature flags", "Users & support", "Privacy requests", "Email & messages",
  "MF Central", "System", "Content & consents", "Scorer review", "Admins & audit"];
const PAGES = [
  ["/admin", "Today"], ["/admin/jobs", "Jobs & schedules"], ["/admin/results", "Stored results"],
  ["/admin/imports", "Imports & data quality"], ["/admin/sources", "Source checks"], ["/admin/settings", "Rules & settings"],
  ["/admin/tax-rules", "Tax rules"], ["/admin/settings/tax-rules", "Tax rules"], ["/admin/reference", "Reference data"], ["/admin/flags", "Feature flags"],
  ["/admin/users", "Users & support"], ["/admin/privacy", "Privacy requests"], ["/admin/email", "Email & messages"],
  ["/admin/mf-central", "MF Central"], ["/admin/system", "System"], ["/admin/content", "Content"],
  ["/admin/scorer-review", "Scorer review"], ["/admin/audit", "Audit log"], ["/admin/admins", "Admins"],
];

const failures = [];
const check = (ok, what) => { if (!ok) failures.push(what); console.log(`${ok ? "ok  " : "FAIL"} ${what}`); };

const STATE = `(() => {
  const side = document.querySelector('[data-testid="mf-ad-sidebar"]');
  const r = side ? side.getBoundingClientRect() : null;
  const cs = side ? getComputedStyle(side) : null;
  const content = document.querySelector('main');
  const shown = (el) => { if (!el) return false; const b = el.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
  return {
    topbarShown: shown(document.querySelector('[data-testid="mf-ad-topbar"]')),
    contentShown: shown(content),
    // Elements a stylesheet (for example an ad blocker's list) turned off: buttons, tables, cards.
    hiddenParts: [...document.querySelectorAll('#root button, #root table, #root h1, #root input')]
      .filter((el) => !shown(el) && el.type !== 'hidden')
      .map((el) => el.tagName.toLowerCase() + '.' + [...el.classList].join('.')).slice(0, 8),
    path: location.pathname,
    sidebar: r ? { x: r.x, y: r.y, w: r.width, h: r.height, display: cs.display, visibility: cs.visibility, opacity: cs.opacity } : null,
    nav: [...document.querySelectorAll('[data-testid="mf-ad-nav-item"]')].map((a) => {
      const b = a.getBoundingClientRect();
      return { label: a.textContent.trim(), visible: b.width > 0 && b.height > 0 && b.x >= 0 && b.right <= innerWidth };
    }),
    h1: content?.querySelector('h1')?.textContent.trim() ?? null,
    text: content?.innerText ?? '',
    crashed: Boolean(document.querySelector('[data-testid="mf-ad-page-error"]')) || /Something went wrong/.test(content?.innerText ?? ''),
    innerWidth,
  };
})()`;

async function main() {
  if (!existsSync(join(DIST, "admin.html"))) throw new Error(`No admin build at ${DIST} (run: vite build --config vite.admin.config.ts)`);
  if (OUT) mkdirSync(OUT, { recursive: true });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const browser = await launch();
  try {
    for (const [width, height] of WIDTHS) {
      for (const [route, heading] of PAGES) {
        const page = await openPage(browser, width, height);
        await page.s("Page.navigate", { url: origin + route });
        const drawn = await page.waitFor(`document.querySelector('main h1') !== null`);
        await sleep(400); // let the page's own data calls settle
        const st = await page.evaluate(STATE);
        const tag = `${width}x${height} ${route}`;
        check(drawn && st.h1 === heading, `${tag}: heading "${heading}" (got ${JSON.stringify(st.h1)})`);
        check(Boolean(st.sidebar) && st.sidebar.x >= 0 && st.sidebar.w >= 200 && st.sidebar.h >= height - 2 && st.sidebar.display !== "none"
          && st.sidebar.visibility !== "hidden" && st.sidebar.opacity !== "0", `${tag}: side menu on screen ${JSON.stringify(st.sidebar)}`);
        const labels = st.nav.map((n) => n.label);
        check(JSON.stringify(labels) === JSON.stringify(OWNER_NAV), `${tag}: side menu lists the Owner's ${OWNER_NAV.length} items (got ${labels.length})`);
        check(st.nav.every((n) => n.visible), `${tag}: every side menu item is inside the window`);
        check(st.topbarShown && st.contentShown, `${tag}: top bar and page area are shown`);
        check(st.hiddenParts.length === 0, `${tag}: no heading, button, table or field is hidden ${JSON.stringify(st.hiddenParts)}`);
        check(!st.crashed, `${tag}: no error screen`);
        check(!/\bundefined\b|\bNaN\b|\[object Object\]/.test(st.text), `${tag}: no undefined/NaN/[object Object] text`);
        check(st.text.trim().length > 40, `${tag}: page is not blank`);
        check(page.errors.length === 0, `${tag}: no console errors ${page.errors.length ? JSON.stringify(page.errors) : ""}`);
        if (width === 1920 || width === 1280) await page.shot(`${width}-${route.replace(/^\/admin\/?/, "").replace(/\//g, "-") || "today"}`);
        await page.close();
      }
    }

    // Top search: pages by name, settings keys, users, and a clear empty state.
    const page = await openPage(browser, 1280, 720);
    await page.s("Page.navigate", { url: `${origin}/admin/system` });
    await page.waitFor(`document.querySelector('main h1') !== null`);
    const typeAndEnter = async (text) => {
      await page.evaluate(`(() => { const i = document.querySelector('[data-testid="mf-ad-search"]'); i.focus(); i.select(); })()`);
      await page.s("Input.insertText", { text });
      await sleep(450);
      await page.s("Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
      await page.s("Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 });
      await sleep(400);
    };
    for (const [query, path] of [["users", "/admin/users"], ["settings", "/admin/settings"], ["vault", "/admin/content"],
      ["consent", "/admin/content"], ["jobs", "/admin/jobs"], ["system", "/admin/system"]]) {
      await typeAndEnter(query);
      const at = await page.evaluate("location.pathname");
      check(at === path, `search "${query}" + Enter opens ${path} (got ${at})`);
    }
    await typeAndEnter("score_visible");
    check(await page.evaluate("location.pathname") === "/admin/settings", `search "score_visible" + Enter opens Rules & settings`);
    await page.evaluate(`(() => { const i = document.querySelector('[data-testid="mf-ad-search"]'); i.focus(); i.select(); })()`);
    await page.s("Input.insertText", { text: "asha" });
    await page.waitFor(`/Users/.test(document.querySelector('[data-testid="mf-ad-search-results"]')?.innerText ?? '')`, 3000);
    check(await page.evaluate(`document.querySelector('[data-testid="mf-ad-search-results"]')?.innerText.includes('0001') ?? false`),
      `search "asha" lists the matching user account`);
    await page.shot("search-asha");
    await typeAndEnter("zzzqqq");
    check(await page.evaluate(`/Nothing matches/.test(document.querySelector('[data-testid="mf-ad-search-results"]')?.innerText ?? '')`),
      `search with no match shows a clear empty-state message`);
    await page.shot("search-no-match");
    check(page.errors.length === 0, `search: no console errors ${JSON.stringify(page.errors)}`);
    await page.close();

    // Settings: the Owner changes explore.score_visible; the POST carries a real boolean.
    const set = await openPage(browser, 1280, 720);
    await set.s("Page.navigate", { url: `${origin}/admin/settings` });
    await set.waitFor(`document.querySelectorAll('[data-testid="mf-ad-settings-row"]').length > 40`);
    for (const key of ["explore.gap_repair_done", "explore.score_visible", "explore.rank_visible.home", "explore.backfill_min_depth"]) {
      check(await set.evaluate(`[...document.querySelectorAll('[data-testid="mf-ad-settings-row"]')].some(r => r.innerText.includes(${JSON.stringify(key)}) && r.querySelector('[data-testid="mf-ad-settings-edit"]'))`),
        `settings row ${key} has a Change button`);
    }
    await set.shot("settings-list");
    await set.evaluate(`[...document.querySelectorAll('[data-testid="mf-ad-settings-row"]')].find(r => r.innerText.includes('explore.score_visible')).querySelector('[data-testid="mf-ad-settings-edit"]').click()`);
    await set.waitFor(`document.querySelector('[data-testid="mf-ad-settings-drawer"]') !== null`);
    await set.evaluate(`(() => {
      const pick = document.querySelector('[data-testid="mf-ad-settings-bool-on"]'); pick.click();
      const ta = document.querySelector('[data-testid="mf-ad-settings-drawer"] textarea');
      const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
      setter.call(ta, 'Show the score on staging'); ta.dispatchEvent(new Event('input', { bubbles: true }));
    })()`);
    await sleep(200);
    await set.shot("settings-drawer-score-visible");
    await set.evaluate(`document.querySelector('[data-testid="mf-ad-settings-schedule"]').click()`);
    await sleep(500);
    const proposal = posts.find((p) => p.path === "/settings");
    check(proposal && proposal.body.key === "explore.score_visible" && proposal.body.value === true && /^\d{4}-\d{2}-\d{2}$/.test(proposal.body.effective_from),
      `settings: Owner proposal posts key, boolean true and a date (${JSON.stringify(proposal?.body)})`);
    check(await set.evaluate(`/Change saved/.test(document.body.innerText)`), "settings: the page confirms the change");
    await set.shot("settings-after-change");
    check(set.errors.length === 0, `settings flow: no console errors ${JSON.stringify(set.errors)}`);
    await set.close();

    // Tax rules (Tax D3): the real seeded rows; the Owner changes one rate with a date and a reason.
    const tax = await openPage(browser, 1280, 720);
    await tax.s("Page.navigate", { url: `${origin}/admin/tax-rules` });
    await tax.waitFor(`document.querySelectorAll('[data-testid="mf-ad-taxrules-row"]').length > 0`);
    check(await tax.evaluate(`document.querySelector('[data-testid="mf-ad-taxrules-row"]').innerText.includes('Equity-oriented')`), "tax rules: the seeded Equity-oriented row is listed");
    await tax.shot("tax-rules-list");
    await tax.evaluate(`document.querySelector('[data-testid="mf-ad-taxrules-change"]').click()`);
    await tax.waitFor(`document.querySelector('[data-testid="mf-ad-taxrules-drawer"]') !== null`);
    await tax.evaluate(`(() => {
      const put = (sel, value, proto) => { const el = document.querySelector(sel); Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value); el.dispatchEvent(new Event('input', { bubbles: true })); };
      put('[data-testid="mf-ad-taxrules-field-ltcg_rate"]', '15', HTMLInputElement.prototype);
      put('[data-testid="mf-ad-taxrules-effective-from"]', '2027-04-01', HTMLInputElement.prototype);
      put('[data-testid="mf-ad-taxrules-reason"]', 'Budget 2027 rate change', HTMLTextAreaElement.prototype);
    })()`);
    await sleep(200);
    await tax.shot("tax-rules-change-drawer");
    await tax.evaluate(`document.querySelector('[data-testid="mf-ad-taxrules-save"]').click()`);
    await sleep(500);
    const taxChange = posts.find((p) => p.path === "/tax-rules/2026-27/1/change");
    check(taxChange && taxChange.body.changes[0].values.ltcg_rate === "0.15" && taxChange.body.effective_from === "2027-04-01" && taxChange.body.reason === "Budget 2027 rate change",
      `tax rules: Owner change posts the new rate, date and reason (${JSON.stringify(taxChange?.body)})`);
    check(await tax.evaluate(`/Change saved: version v2026.2/.test(document.body.innerText)`), "tax rules: the page confirms the change");
    check(tax.errors.length === 0, `tax rules flow: no console errors ${JSON.stringify(tax.errors)}`);
    await tax.close();

    // Content: Vault consent -> Record approval -> Publish (needs legal OK).
    const con = await openPage(browser, 1280, 720);
    await con.s("Page.navigate", { url: `${origin}/admin/content` });
    await con.waitFor(`document.querySelectorAll('[data-testid="mf-ad-content-row"]').length > 0`);
    check(await con.evaluate(`/Vault: storing documents/.test(document.querySelector('main').innerText)`), "content: Vault: storing documents is listed");
    check(await con.evaluate(`document.querySelector('[data-testid="mf-ad-content-help"]') !== null`), "content: the page explains the approve-then-publish steps");
    await con.evaluate(`[...document.querySelectorAll('[data-effect="select-content-version"]')].find(b => b.textContent.includes('Vault: storing documents')).click()`);
    await sleep(200);
    await con.shot("content-vault-selected");
    const reasonAndConfirm = async (effect) => {
      await con.evaluate(`document.querySelector('[data-effect="${effect}"]').click()`);
      await con.waitFor(`document.querySelector('[role="dialog"] textarea') !== null`);
      await con.evaluate(`(() => { const ta = document.querySelector('[role="dialog"] textarea');
        const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
        setter.call(ta, 'Legal OK received'); ta.dispatchEvent(new Event('input', { bubbles: true })); })()`);
      await sleep(100);
      await con.evaluate(`document.querySelector('[data-effect="confirm-content-action"]').click()`);
      await sleep(500);
    };
    await reasonAndConfirm("approve-content");
    check(posts.some((p) => /\/content\/.+\/approve$/.test(p.path)), "content: Record approval posts to /content/{id}/approve");
    await reasonAndConfirm("publish-content");
    check(posts.some((p) => /\/content\/.+\/publish$/.test(p.path)), "content: Publish posts to /content/{id}/publish");
    await con.shot("content-vault-published");
    check(con.errors.length === 0, `content flow: no console errors ${JSON.stringify(con.errors)}`);
    await con.close();
  } finally {
    browser.close();
    server.close();
  }
  check(unmocked.size === 0, `every API call the pages made is mocked ${[...unmocked].join(", ")}`);
  console.log(`\n${failures.length === 0 ? "PASS" : `FAIL (${failures.length})`}`);
  process.exit(failures.length === 0 ? 0 : 1);
}

main().catch((error) => { console.error(error); process.exit(2); });
