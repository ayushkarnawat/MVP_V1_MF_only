"""The single catalogue of page and part labels for recorded route patterns."""
PART_NAMES: dict[str, tuple[str, str]] = {
    "job:pdf_full": ("PDF reports", "Full report"),
    "job:pdf_sections": ("PDF reports", "Selected sections"),
    "job:pdf_document": ("PDF reports", "Tax and journal documents"),
    "job:analytics_rebuild": ("After an import", "Analytics rebuild"),
    "POST /imports/parse": ("Statement upload", "Reading the statement"),
    "POST /imports/confirm": ("Statement upload", "Saving the statement"),
    "GET /analytics/{scope}": ("Mutual Funds", "Analytics sections"),
    "GET /household/search-index": ("Search", "Search"),
    "GET /journal/notes": ("Journal", "Notes"),
    "GET /journal/timeline": ("Journal", "Timeline"),
}

for prefix in ("/household/aggregate", "/household-members/{member_id}"):
    for suffix, name in (("holdings", "Holdings"), ("allocation", "Allocation"), ("sips", "SIPs"),
                         ("sips/monthly", "SIPs of a month"), ("cash-flow", "Cash flow"),
                         ("snapshots", "Value history"), ("snapshots/{month}", "Month detail"),
                         ("distributor-comparison", "Distributor comparison")):
        PART_NAMES["GET " + prefix + "/" + suffix] = ("Mutual Funds", name)
    for suffix, name in (("portfolio-summary", "Summary"), ("portfolio-allocation", "Allocation"),
                         ("portfolio-value-series", "Value over time"), ("portfolio-insights", "Insights")):
        PART_NAMES["GET " + prefix + "/" + suffix] = ("Portfolio", name)
    for suffix, name in (("summary", "Summary"), ("allocation", "Allocation"), ("benchmarks", "Benchmarks"),
                         ("movers", "Movers"), ("news", "News"), ("worth-a-look", "Worth a look")):
        PART_NAMES["GET " + prefix + "/home/" + suffix] = ("Home", name)

for suffix, name in (("summary", "Summary"), ("insights", "Insights")):
    PART_NAMES["GET /fund-page/{scheme_id}/" + suffix] = ("Fund page", name)
for suffix, name in (("home", "Home"), ("funds", "Fund list"), ("compare", "Compare"), ("watchlist", "Watchlist"),
                     ("funds/{scheme_id}/overview", "Fund overview"), ("funds/{scheme_id}/returns", "Fund returns"),
                     ("funds/{scheme_id}/risk", "Fund risk")):
    PART_NAMES["GET /explore/" + suffix] = ("Explore", name)
for suffix, name in (("dashboard", "Dashboard"), ("holdings/{id}", "Holding"), ("past", "Past holdings"),
                     ("benchmark", "Benchmark"), ("schemes", "Schemes"), ("sgb-series", "SGB series"),
                     ("rough-prompts", "Prompts"), ("holdings/{id}/reminders", "Reminders"),
                     ("holdings/{id}/splits", "Splits")):
    PART_NAMES["GET /gold/" + suffix] = ("Gold", name)
for suffix, name in (("dashboard", "Dashboard"), ("properties/{id}", "Property"), ("past", "Past properties"),
                     ("estimate", "Estimate"), ("stamp-duty", "Stamp duty"),
                     ("properties/{id}/growth", "Growth"), ("properties/{id}/ready-reckoner", "Ready reckoner"),
                     ("properties/{id}/reminders", "Reminders")):
    PART_NAMES["GET /real-estate/" + suffix] = ("Real Estate", name)


def names_for(part: str) -> tuple[str, str]:
    return PART_NAMES.get(part, ("Other", part))
