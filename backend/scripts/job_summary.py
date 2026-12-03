import json
from decimal import Decimal
from typing import Any


def _decimal(value: Any) -> str:
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError("Summary values must be JSON serializable")


def emit_summary(**counts: Any) -> None:
    print("JOB_SUMMARY " + json.dumps(counts, sort_keys=True, separators=(",", ":"), default=_decimal, allow_nan=False))
