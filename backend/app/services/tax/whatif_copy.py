"""Approved calculator copy shared by the what-if responses."""
from typing import Literal

BlockedReason = Literal['elss_lock_in', 'unknown_date', 'pledged', 'redemption_blocked', 'nav_2018_missing']

DISCLAIMER_LINE_1 = 'This is a calculator, not a recommendation. You choose the funds and the returns.'
DISCLAIMER_BANNER = DISCLAIMER_LINE_1 + ' Nothing here suggests what to buy or sell.'
STANDARD_LINE = 'Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.'
BLOCKED_TEXT: dict[BlockedReason, str] = {
    'elss_lock_in': 'Lock-in till {date}',
    'unknown_date': 'Purchase date unknown',
    'pledged': 'Pledged (lien)',
    'redemption_blocked': 'Redemption not allowed',
    'nav_2018_missing': '31 Jan 2018 NAV missing',
}
BLOCKED_FIX: dict[BlockedReason, str | None] = {
    'elss_lock_in': '3-year ELSS lock-in, per instalment',
    'unknown_date': 'Upload a full-history statement',
    'pledged': 'Shown only when MF Central data has it',
    'redemption_blocked': None,
    'nav_2018_missing': None,
}
PLEDGES_NOT_CHECKED = "Pledges not checked: your statement doesn't show them."
FACT_OLDEST_LOTS = 'Taken from the oldest lots across {n} folios.'
FACT_SIP = 'An SIP of ₹{amount} runs on the {day}; future instalments are not part of this comparison'
FACT_SAME_HOUSE = 'A switch inside the same fund house is still a sale for tax.'
FACT_REGULAR_TO_DIRECT = 'Moving from a regular plan to the direct plan of the same fund is still a sale for tax.'
FACT_LOAD_ENDS = 'Lot {n}: exit load ends in {d} days'
FACT_BECOMES_LONG = 'Lot {n}: becomes long-term in {d} days'
INCOME_BAND_TEXT = {
    'up_to_50l': 'Up to ₹50 lakh',
    '50l_1cr': '₹50 lakh to ₹1 crore',
    '1cr_2cr': '₹1 crore to ₹2 crore',
    '2cr_5cr': '₹2 crore to ₹5 crore',
    'above_5cr': 'Above ₹5 crore',
}
