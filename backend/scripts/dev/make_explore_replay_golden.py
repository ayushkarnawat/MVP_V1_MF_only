"""Rebuild frontend replay expectations with backend Decimal and production XIRR.

Run from backend: python scripts/dev/make_explore_replay_golden.py
"""
from __future__ import annotations

import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))
from app.services.analytics.xirr import xirr  # noqa: E402


def expected(series: dict, inputs: dict) -> dict:
    points = [point for point in series["fund"] if point["date"][:7] >= inputs["startMonth"] and point["value"] is not None]
    start = points[0]["date"][:7]
    start_index = int(start[:4]) * 12 + int(start[5:7])
    units = Decimal(0)
    invested = Decimal(0)
    benchmark_units = Decimal(0)
    flows = []
    benchmark = {point["date"]: point["value"] for point in series["benchmark"] or []}
    for point in points:
        month = point["date"][:7]
        elapsed = int(month[:4]) * 12 + int(month[5:7]) - start_index
        buys = elapsed == 0 if inputs["mode"] == "lumpsum" else elapsed % (1 if inputs["frequency"] == "monthly" else 3) == 0
        if buys:
            amount = Decimal(inputs["amount"])
            if inputs["mode"] == "sip":
                amount *= (1 + Decimal(inputs.get("stepUpPct", "0")) / 100) ** (elapsed // 12)
            units += amount / Decimal(point["value"])
            invested += amount
            price = benchmark.get(point["date"])
            benchmark_units = None if benchmark_units is None or price is None else benchmark_units + amount / Decimal(price)
            flows.append((date.fromisoformat(f'{month}-{inputs["dayOfMonth"]:02d}'), -amount))
    last = points[-1]
    value = units * Decimal(last["value"])
    rate = xirr([*flows, (date.fromisoformat(last["date"]), value)])
    benchmark_price = benchmark.get(last["date"])
    return {
        "invested": str(invested), "value": str(value), "gain": str(value - invested),
        "xirrOrCagr": str(rate) if rate is not None else None,
        "benchmarkValue": str(benchmark_units * Decimal(benchmark_price)) if benchmark_units is not None and benchmark_price is not None else None,
        "categoryValue": None, "instalments": len(flows), "actualStartMonth": start,
        "startAdjusted": start != inputs["startMonth"],
    }


def main() -> None:
    series = json.loads((BACKEND / "tests/golden/explore/calc_series.json").read_bytes())
    base = {"mode": "sip", "amount": "1000", "startMonth": "2026-01", "dayOfMonth": 1, "frequency": "monthly"}
    cases = [
        ("monthly SIP", {}), ("quarterly SIP", {"frequency": "quarterly"}),
        ("step-up", {"stepUpPct": "10"}), ("lump sum", {"mode": "lumpsum", "amount": "100000"}),
        ("young fund", {"startMonth": "2020-01"}),
    ]
    result = []
    for name, changes in cases:
        inputs = base | changes
        result.append({"name": name, "input": inputs, "expected": expected(series, inputs)})
    destination = BACKEND.parent / "frontend/src/features/explore/calc/replay.golden.json"
    destination.write_bytes((json.dumps(result, indent=2) + "\n").encode("utf-8"))
    print(f"Wrote {len(result)} replay cases to {destination}")


if __name__ == "__main__":
    main()
