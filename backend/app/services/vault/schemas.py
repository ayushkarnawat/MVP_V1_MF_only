from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Bucket:
    bytes: int = 0
    files: int = 0


@dataclass(frozen=True)
class StorageSummary:
    used_bytes: int
    limit_bytes: int
    pct: Decimal
    statements: Bucket
    uploads: Bucket
    reports: Bucket
    large_photos: Bucket
    old_reports: Bucket
    sold_funds: Bucket
