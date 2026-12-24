"""Measure concurrent page GETs; use MEASURE_TOKEN for authentication.

Run from backend: python scripts/measure_pages.py --base URL --pages all
Times measure the wall time of a page's GET batch, excluding discovery and cold-cmd.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import statistics
import subprocess
import sys
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx


# Family view, default tabs. Analytics returns all sections in one reply.
# Sources: features/{mutual-funds,portfolio,history,explore,gold,real-estate,home}/*api.ts.
PAGES: dict[str, tuple[str, ...]] = {
    "overview": (
        "/household/aggregate/holdings", "/household/aggregate/snapshots",
        "/household/aggregate/allocation", "/household/aggregate/sips?include_stopped=true",
        "/analytics/{scope}", "/household/aggregate/portfolio-insights?include=synopsis",
        "/household/aggregate/home/benchmarks", "/household/aggregate/home/wealth-series?period=1Y",
    ),
    "portfolio": (
        "/household/aggregate/portfolio-summary", "/household/aggregate/portfolio-allocation",
        "/household/aggregate/portfolio-value-series?days=30", "/household/aggregate/portfolio-insights",
        "/household-members/{member_id}/portfolio-summary",
    ),
    "holdings": ("/analytics/{scope}", "/household/aggregate/fund-xray"),
    "transactions": ("/analytics/{scope}",),
    "analytics": ("/analytics/{scope}",),
    "history": ("/household/aggregate/snapshots",),
    "explore-fund": (
        "/explore/funds/{scheme_id}/overview", "/explore/funds/{scheme_id}/calc-series",
        "/explore/funds/{scheme_id}/score",
    ),
    "gold": ("/gold/dashboard?scope={scope}",),
    "real-estate": ("/real-estate/dashboard?scope={scope}",),
    "tax": ("/tax-gains/years", "/household/aggregate/tax-gains?tax_year={tax_year}"),
    "home": (
        "/household/aggregate/home/summary", "/household/aggregate/home/benchmarks",
        "/household/aggregate/home/allocation", "/household/aggregate/home/worth-a-look",
        "/household/aggregate/home/movers?by=sector", "/household/aggregate/home/news",
        "/household/aggregate/home/wealth-series?period=1M",
    ),
}


# When a reply was worked out, not what it says: two servers never share it.
CLOCK_KEYS = {"computed_at", "generated_at"}


def faster(a: list[float], b: list[float]) -> bool:
    """B must have a lower median and win at least 80% of paired runs."""
    return bool(
        a and len(a) == len(b)
        and all(math.isfinite(v) for v in a + b)
        and statistics.median(b) < statistics.median(a)
        and sum(y < x for x, y in zip(a, b)) * 10 >= len(a) * 8
    )


def same_reply(a: Any, b: Any) -> list[str]:
    """Compare JSON recursively, preserving types, decimal strings and order."""
    def differences(left: Any, right: Any, path: str, key: str = "") -> list[str]:
        if "xirr" in key.lower() and not isinstance(left, bool) and not isinstance(right, bool):
            try:
                x, y = Decimal(str(left)), Decimal(str(right))
                if x.is_finite() and y.is_finite() and abs(x - y) < Decimal("1E-9"):
                    return []
            except InvalidOperation:
                pass
        if type(left) is not type(right):
            return [path or "$"]
        if key in CLOCK_KEYS and isinstance(left, str):
            return []
        if isinstance(left, dict):
            result = []
            for name in sorted(left.keys() | right.keys()):
                child = f"{path}.{name}" if path else name
                result.extend(
                    [child] if name not in left or name not in right
                    else differences(left[name], right[name], child, name)
                )
            return result
        if isinstance(left, list):
            result = []
            for index in range(max(len(left), len(right))):
                child = f"{path}[{index}]"
                result.extend(
                    [child] if index >= len(left) or index >= len(right)
                    else differences(left[index], right[index], child, key)
                )
            return result
        return [] if left == right else [path or "$"]

    return differences(a, b, "")


async def _discover(client: httpx.AsyncClient) -> dict[str, Any]:
    members_reply = await client.get("household-members")
    members_reply.raise_for_status()
    members = members_reply.json()
    holdings_reply = await client.get("household/aggregate/holdings")
    holdings_reply.raise_for_status()
    holdings = holdings_reply.json()["holdings"]
    years_reply = await client.get("tax-gains/years")
    years = years_reply.json().get("available_years") if years_reply.is_success else None
    return {
        "scope": "combined",
        "tax_year": quote(str(years[0]), safe="") if years else None,
        "member_ids": [quote(str(member["id"]), safe="") for member in members],
        "scheme_id": next((quote(str(row["scheme_id"]), safe="") for row in holdings if row.get("scheme_id")), None),
    }


async def _batch(client: httpx.AsyncClient, paths: list[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    async def get(path: str) -> tuple[str, dict[str, Any], Any]:
        start = time.perf_counter()
        try:
            response = await client.get(path.lstrip("/"))
            record = {"status": response.status_code}
            if not response.is_success:
                return path, record, None
            record["seconds"] = time.perf_counter() - start
            # Preserve JSON numeric precision as well as decimal strings.
            body = json.loads(response.text, parse_float=Decimal)
            return path, record, body
        except (httpx.HTTPError, ValueError):
            return path, {"status": "ERROR"}, None

    start = time.perf_counter()
    replies = await asyncio.gather(*(get(path) for path in paths))
    records = {path: record for path, record, _ in replies}
    run: dict[str, Any] = {"replies": records}
    if all(isinstance(r["status"], int) and 200 <= r["status"] < 300 for r in records.values()):
        run["seconds"] = time.perf_counter() - start
    return run, {path: body for path, _, body in replies}


async def _measure(args: argparse.Namespace, token: str, transport: httpx.AsyncBaseTransport | None) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(base_url=args.base.rstrip("/") + "/", headers=headers, transport=transport, timeout=120, follow_redirects=False) as a:
        context = await _discover(a)
        async with httpx.AsyncClient(base_url=(args.base_b or args.base).rstrip("/") + "/", headers=headers, transport=transport, timeout=120, follow_redirects=False) as b:
            pages = {}
            for page in args.selected:
                paths = []
                for pattern in PAGES[page]:
                    if any("{" + key + "}" in pattern and context[key] is None for key in ("scheme_id", "tax_year")):
                        continue
                    ids = context["member_ids"] if "{member_id}" in pattern else [""]
                    for member_id in ids:
                        paths.append(pattern.format(scope=context["scope"], scheme_id=context["scheme_id"], member_id=member_id, tax_year=context["tax_year"]))
                row: dict[str, Any] = {"A": [], "B": [], "faster": False, "same_data": None, "differences": []}
                if not paths:
                    row["unavailable"] = "No held fund available"
                    pages[page] = row
                    continue
                for repeat in range(args.repeat):
                    bodies = []
                    for label, client in (("A", a), ("B", b)) if args.base_b else (("A", a),):
                        if args.cold_cmd:
                            subprocess.run(args.cold_cmd, shell=True, check=True, capture_output=True)
                        run, body = await _batch(client, paths)
                        row[label].append(run)
                        bodies.append(body)
                    if args.same:
                        for path in paths:
                            ok = all(isinstance(row[label][-1]["replies"][path]["status"], int) and 200 <= row[label][-1]["replies"][path]["status"] < 300 for label in ("A", "B"))
                            diff = same_reply(bodies[0][path], bodies[1][path]) if ok else ["HTTP error"]
                            if diff:
                                row["differences"].append({"repeat": repeat + 1, "address": path, "paths": diff})
                if args.base_b:
                    if all("seconds" in run for label in ("A", "B") for run in row[label]):
                        row["faster"] = faster([run["seconds"] for run in row["A"]], [run["seconds"] for run in row["B"]])
                    if args.same:
                        row["same_data"] = not row["differences"]
                pages[page] = row
            return {"repeat": args.repeat, "pages": pages}


def _cell(runs: list[dict[str, Any]]) -> str:
    if not runs:
        return "-"
    errors = sorted({f"{path}: HTTP {r['status']}" for run in runs for path, r in run["replies"].items() if not isinstance(r["status"], int) or not 200 <= r["status"] < 300})
    return "; ".join(errors) if errors else f"{statistics.median(run['seconds'] for run in runs) * 1000:.2f} ms"


def main(argv: list[str] | None = None, *, transport: httpx.AsyncBaseTransport | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--base-b")
    parser.add_argument("--pages", default="all")
    parser.add_argument("--repeat", type=int, default=10)
    parser.add_argument("--cold-cmd")
    parser.add_argument("--same", action="store_true")
    parser.add_argument("--out", default="measure_pages.json")
    args = parser.parse_args(argv)
    if args.same and not args.base_b:
        parser.error("--same requires --base-b")
    args.selected = list(PAGES) if args.pages == "all" else args.pages.split(",")
    if args.repeat < 1 or any(page not in PAGES for page in args.selected):
        parser.error("use a positive --repeat and known --pages: " + ",".join(PAGES))
    token = os.environ.get("MEASURE_TOKEN")
    if not token:
        print("Set MEASURE_TOKEN before measuring.", file=sys.stderr)
        return 1
    try:
        result = asyncio.run(_measure(args, token, transport))
        serialized = json.dumps(result, indent=2).replace(token, "[REDACTED]")
        Path(args.out).write_text(serialized + "\n", encoding="utf-8")
        lines = ["| Page | A | B | Faster | Same data |", "| --- | --- | --- | --- | --- |"]
        for page, row in result["pages"].items():
            same = "-" if row["same_data"] is None else ("yes" if row["same_data"] else "no")
            win = "yes" if row["faster"] else ("no" if args.base_b else "-")
            lines.append(f"| {page} | {row.get('unavailable') or _cell(row['A'])} | {_cell(row['B'])} | {win} | {same} |")
        print("\n".join(lines).replace(token, "[REDACTED]"))
        return 0
    except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
        print("Measurement failed: check discovery responses, connection, cold command and output path.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
