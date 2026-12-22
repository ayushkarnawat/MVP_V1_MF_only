"""Named AMC failures shared by the factsheet and holdings jobs."""
from collections.abc import Iterable
from datetime import date
from typing import Literal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.degraded import DegradedPart
from app.models.reference import Scheme
from app.services.admin import degraded
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS
from app.services.explore.held import _folio_balances

AlertKind = Literal["refused", "no_file_found", "date_not_readable", "could_not_read", "weights_do_not_add_up", "due_by_hand"]
FEATURES = {"holdings": "AMC holdings", "factsheet": "AMC factsheets"}
MAP: dict[str, AlertKind] = {
    **{f"http_{status}": "could_not_read" for status in range(400, 600)},
    **{f"site_error_http_{status}": "could_not_read" for status in range(500, 600)},
    **{f"{prefix}{status}": "refused" for prefix in ("http_", "refused_http_") for status in (401, 403, 406, 429)},
    **{cause: "no_file_found" for cause in ("target_month_not_published", "no_file_found_after_deadline", "file_not_found", "no_file_found", "no_factsheet_link", "no_landing_url", "no_link", "not_out_yet", "stale_month")},
    **{cause: "could_not_read" for cause in ("unreadable_file", "download_failed", "fetch_failed", "not_a_factsheet", "not_a_workbook", "timeout", "network_error", "parse_or_code_error", "matching_collapsed", "no_funds_matched", "error")},
    "date_not_readable": "date_not_readable", "failed_sum_check": "weights_do_not_add_up",
    "manual_upload_pending": "due_by_hand", "due_by_hand": "due_by_hand",
    "name_not_in_scheme_master": "could_not_read",
}
PLAIN = {"refused": "the site refused our server", "no_file_found": "no file found",
         "date_not_readable": "date not readable", "could_not_read": "could not read the file",
         "weights_do_not_add_up": "weights do not add up", "due_by_hand": "due by hand"}
# No saved AMFI factsheet directory fixture identifies exclusions yet.
NOT_EXPECTED: frozenset[str] = frozenset()


# After this many days past the month end, "not listed yet" on a page the server browser visits needs a person.
BROWSER_WAIT_DAYS = 10


def alert_kind(cause: str) -> AlertKind | None:
    return MAP.get(cause, "could_not_read")


def house_detail(cause: str, users: int) -> str:
    plain = {"stale_month": "not out yet", "timeout": "the site timed out",
             "no_landing_url": "no landing url", "no_factsheet_link": "no factsheet link",
             "not_a_factsheet": "not a factsheet", "no_funds_matched": "no funds matched",
             "matching_collapsed": "matching collapsed",
             "name_not_in_scheme_master": "name not in scheme master"}.get(cause, PLAIN[alert_kind(cause)])
    return plain + (f"; held by {users} of our users" if users else "")


def report_house(kind: str, amc_name: str, reason: AlertKind, detail: str, *, today: date) -> None:
    if today.day >= 10:
        degraded.record_degraded(FEATURES[kind], reason, amc_name, detail)


def only_part_loaded(files_now: int, files_last_month: int) -> bool:
    """For a house where the server browser fetches some files and a person the rest (Bandhan: 1 of about 78).

    Its one automatic file must not make the month look finished. Half, because funds close and files are renamed.
    """
    return files_now * 2 < files_last_month


def close_house(db: Session, kind: str, amc_name: str) -> None:
    feature = FEATURES[kind]
    db.execute(delete(DegradedPart).where(DegradedPart.feature == feature, DegradedPart.scope_key == amc_name))
    for key in list(degraded._last_written):
        if key[0] == feature and key[2] == amc_name:
            degraded._last_written.pop(key, None)


def held_by_users(db: Session) -> dict[str, int]:
    balances = _folio_balances()
    return dict(db.execute(select(Scheme.amc_name, func.count(func.distinct(balances.c.user_id)))
                          .join(balances, balances.c.scheme_id == Scheme.id)
                          .where(balances.c.units > 0).group_by(Scheme.amc_name)).all())


def _normal(name: str) -> str:
    return " ".join(name.casefold().replace(".", "").split())


def new_or_renamed_houses(db: Session, listed: Iterable[str]) -> list[str]:
    known = {_normal(entry.directory_name) for entry in AMC_RESOLVERS.values()}
    known.update(_normal(name) for name in NOT_EXPECTED)
    known.update(_normal(name) for name in db.scalars(select(DegradedPart.scope_key).where(
        DegradedPart.feature == FEATURES["factsheet"], DegradedPart.kind == "new_house")))
    new = []
    for name in listed:
        normalized = _normal(name)
        if normalized not in known:
            known.add(normalized)
            new.append(name)
            degraded.record_degraded("AMC factsheets", "new_house", name, "Not in our list of fund houses")
    return new
