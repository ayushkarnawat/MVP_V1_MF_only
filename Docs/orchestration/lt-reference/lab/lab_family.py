"""LT-5: the Portfolio page asks per member (A) or reads member_totals (B). Same server, same data."""
import asyncio, httpx, os, sys, time
sys.path.insert(0, "scripts"); from measure_pages import PAGES, faster
from decimal import Decimal
H = {"Authorization": "Bearer " + os.environ["MEASURE_TOKEN"]}; BASE = "http://127.0.0.1:55491"
async def main():
    async with httpx.AsyncClient(base_url=BASE, headers=H, timeout=120) as c:
        ids = [m["id"] for m in (await c.get("/household-members")).json()]
        P = [p for p in PAGES["portfolio"] if "{" not in p]; one = [f"/household-members/{i}/portfolio-summary" for i in ids]
        async def batch(paths):
            await c.get("/lab/cold") if os.environ.get("COLD") else None
            t = time.perf_counter(); r = await asyncio.gather(*(c.get(p) for p in paths)); return time.perf_counter() - t, r
        A, B = [], []
        for _ in range(10):
            t, r = await batch(P + one); A.append(t); old = [Decimal(x.json()["total_value"]) for x in r[len(P):]]
            t, r = await batch(P); B.append(t); new = {x["id"]: Decimal(x["value"]) for x in r[0].json()["member_totals"]}
            assert [new[i] for i in ids] == old, (old, new)
        A2, B2 = sorted(A), sorted(B); print("LT-5", "cold" if os.environ.get("COLD") else "warm", f"{(A2[4]+A2[5])/2:.2f} s -> {(B2[4]+B2[5])/2:.2f} s", "faster", faster(A, B), "same totals True")
asyncio.run(main())
