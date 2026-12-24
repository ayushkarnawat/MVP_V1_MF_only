"""LT-7 on a 10 Mbit line, in turns: compressed replies (A 55490 plain, B 55491 with switch 7), then files kept for a year (55501 no, 55506 yes)."""
import asyncio, os, sys, time
sys.path.insert(0, os.path.expanduser("~/lt-harness/be/scripts")); from measure_pages import faster
from playwright.async_api import async_playwright
mid = lambda x: (sorted(x)[4] + sorted(x)[5]) / 2
NET = {"offline": False, "latency": 40, "downloadThroughput": 10e6 / 8, "uploadThroughput": 5e6 / 8}
ASK = """async([p,u])=>{const t=performance.now();const r=await fetch(`http://127.0.0.1:${p}${u}`,{headers:{Authorization:'Bearer harness-token'},cache:'no-store'});const x=await r.text();return [performance.now()-t,x.length,x]}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--disable-web-security"]); pg = await b.new_page(); s = await pg.context.new_cdp_session(pg); await s.send("Network.enable"); await s.send("Network.emulateNetworkConditions", NET)
        await pg.goto("http://127.0.0.1:55501/login")
        for u in ("/analytics/combined", "/household/aggregate/holdings"):
            for q in (55490, 55491): await pg.evaluate(ASK, [q, u])
            A, B, same = [], [], True
            for _ in range(10):
                a = await pg.evaluate(ASK, [55490, u]); c = await pg.evaluate(ASK, [55491, u]); A.append(a[0]); B.append(c[0]); same &= a[1] == c[1]
            print("compressed", u, a[1] // 1024, f"KB of text, {mid(A):.0f} ms -> {mid(B):.0f} ms faster {faster(A, B)} same length {same}")
        async def visit(port):
            c = await b.new_context(viewport={"width": 1440, "height": 900}); T = []
            for k in range(2):
                pg = await c.new_page(); s = await c.new_cdp_session(pg); await s.send("Network.enable"); await s.send("Network.emulateNetworkConditions", NET)
                t = time.perf_counter(); await pg.goto(f"http://127.0.0.1:{port}/login", wait_until="commit"); await pg.locator("button:visible, input:visible").first.wait_for(); T.append(time.perf_counter() - t); await pg.wait_for_load_state("networkidle"); await pg.close()
            await c.close(); return T[1]
        A, B = [], []; await visit(55501); await visit(55506)
        for _ in range(10): A.append(await visit(55501)); B.append(await visit(55506))
        print(f"kept files, second visit: {mid(A):.2f} s -> {mid(B):.2f} s faster {faster(A, B)}"); await b.close()
asyncio.run(main())
