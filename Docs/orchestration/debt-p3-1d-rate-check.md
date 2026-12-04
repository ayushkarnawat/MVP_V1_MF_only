# P3 Task 8: Nifty 1D Rate check (5 Dec 2026) — NOT RUN, series stays off

**Result:** gap recorded; `nifty_1d_rate` stays `active=False` in `benchmark_registry.py`. No code changed.

**Why it was not run:** the check needs two inputs this workstation does not have. (1) Stored daily levels of the Nifty 1D Rate series, which exist only on the staging/production database (the local `unifolio_dev.db` holds none). (2) Printed 1Y, 3Y and 5Y returns of three liquid funds taken from factsheets at one exact as-on date. Typing numbers from memory would break the script's own rule ("printed inputs must come from a factsheet at that exact as-on date"). Nothing was invented.

**How to close it (about 15 minutes, after the MF release has the series loaded):**
1. Pick three liquid funds and one month-end; copy each factsheet's printed Nifty 1D Rate Index 1Y, 3Y, 5Y figures for that date.
2. On the VM, read-only: `python scripts/benchmark_series_check.py --index nifty_1d_rate --as-of <date> --printed 1Y=<x> --printed 3Y=<y> --printed 5Y=<z>` (three runs, one per fund's printed benchmark row).
3. Tolerance is the script's own `SERIES_TOLERANCE_PP` (0.05; the plan said 0.01 — the owner decides which applies; 0.05 is what arbitrage passed under).
4. If all three are within tolerance: set `active=True` on that `IndexSpec` with a test, and log it. If not: record the differences here and leave it off.

**Effect while off:** debt funds in the money-market and liquid types show no benchmark line against this index; the peer median (Task 4) is their yardstick. Nothing else depends on it.
