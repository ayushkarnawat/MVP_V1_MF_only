"""Before and after numbers for one household on staging: page times and its SIP list.

    docker compose exec -T -e PYTHONPATH=/app -e QA_EMAIL backend /app/docker-entrypoint.sh \\
        python /tmp/measure_release_staging.py --repeat 10 --sips

Inserts ONE temporary session for the account in QA_EMAIL and deletes it again, also when the run fails.
Prints times, counts and the household's SIP rows; never the token, the address or a member's name.
Needs measure_pages.py beside it. For the QA household with invented data only.
"""
import argparse
import os
import sys
from collections import Counter
from pathlib import Path

import httpx

sys.path[:0] = [str(Path(__file__).resolve().parent), "/app", "/app/scripts"]

import measure_export_staging as export_timing  # noqa: E402
import measure_pages  # noqa: E402


def print_sips(base: str, token: str) -> None:
    with httpx.Client(base_url=base, headers={"Authorization": f"Bearer {token}"}, timeout=120) as client:
        reply = client.get("/household/aggregate/sips", params={"include_stopped": "true"})
        reply.raise_for_status()
        rows = reply.json()["sips"]
    print("SIPs:", dict(Counter(row["status"] for row in rows)))
    for row in sorted(rows, key=lambda r: (r["scheme_name"], r["sip_date"], r["sip_amount"])):
        print(f"  {row['status']:8} last paid {row['sip_date']}  {row['sip_amount']:>12} x{row['series_count']}  {row['scheme_name']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--pages", default="all")
    parser.add_argument("--repeat", type=int, default=10)
    parser.add_argument("--sips", action="store_true")
    args = parser.parse_args(argv)
    email = os.environ.get("QA_EMAIL")
    found = export_timing.resolve_user(email) if email else []
    if len(found) != 1:
        print("No account found: set QA_EMAIL to the QA household's sign-in address.")
        return 1
    db, session_id, token = export_timing.mint_session(found[0])
    try:
        os.environ["MEASURE_TOKEN"] = token
        code = measure_pages.main(["--base", args.base, "--pages", args.pages, "--repeat", str(args.repeat),
                                   "--out", "/tmp/measure_pages.json"])
        if args.sips:
            print_sips(args.base, token)
        return code
    finally:
        os.environ.pop("MEASURE_TOKEN", None)
        export_timing.remove_minted_session(db, session_id)
        print("temporary session deleted")


if __name__ == "__main__":
    raise SystemExit(main())
