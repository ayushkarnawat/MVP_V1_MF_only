"""Map of app places for Mira's 'Show me where' (A11)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Place:
    href: str
    card: str | None
    label: str
    steps: tuple[tuple[str, str], ...]
    keywords: tuple[str, ...]
    sensitive: bool = False


WHERE: dict[str, Place] = {
    "home": Place(
        href="/home",
        card="home-wealth",
        label="Home",
        steps=(("home_nav", "/home"), ("home_wealth_card", "/home"), ("home_period", "/home")),
        keywords=("home", "dashboard", "wealth", "net worth", "होम", "घर", "कुल पैसा"),
    ),
    "home_allocation": Place(
        href="/home",
        card="home-allocation",
        label="Asset allocation",
        steps=(("home_nav", "/home"), ("home_alloc_card", "/home"), ("home_alloc_view", "/home")),
        keywords=("asset allocation", "allocation split", "एसेट अलोकेशन"),
    ),
    "portfolio": Place(
        href="/portfolio",
        card=None,
        label="Portfolio",
        steps=(("portfolio_nav", "/portfolio"), ("portfolio_summary", "/portfolio")),
        keywords=("portfolio", "पोर्टफोलियो"),
    ),
    "mutual_funds": Place(
        href="/portfolio/mutual-funds",
        card="mf-overview-glance",
        label="Mutual Funds",
        steps=(("portfolio_nav", "/portfolio"), ("mf_nav", "/portfolio/mutual-funds"), ("mf_glance", "/portfolio/mutual-funds")),
        keywords=("mutual fund", "mutual funds", "mf overview", "म्यूचुअल फंड", "फंड"),
    ),
    "mf_performance": Place(
        href="/portfolio/mutual-funds/performance",
        card=None,
        label="Performance",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_perf", "/portfolio/mutual-funds/performance"), ("choose_period", "/portfolio/mutual-funds/performance")),
        keywords=("performance", "xirr", "returns", "रिटर्न", "प्रदर्शन"),
    ),
    "mf_allocation": Place(
        href="/portfolio/mutual-funds/allocation",
        card=None,
        label="MF Allocation",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_alloc", "/portfolio/mutual-funds/allocation"), ("mf_alloc_tab", "/portfolio/mutual-funds/allocation")),
        keywords=("mf allocation", "category split", "fund allocation"),
    ),
    "mf_holdings": Place(
        href="/portfolio/mutual-funds/holdings",
        card=None,
        label="Holdings",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_holdings", "/portfolio/mutual-funds/holdings"), ("mf_holdings_row", "/portfolio/mutual-funds/holdings")),
        keywords=("holdings", "my funds", "schemes", "होल्डिंग", "निवेश"),
    ),
    "mf_xray": Place(
        href="/portfolio/mutual-funds/holdings/x-ray",
        card=None,
        label="Portfolio X-Ray",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_holdings", "/portfolio/mutual-funds/holdings"), ("mf_xray", "/portfolio/mutual-funds/holdings/x-ray")),
        keywords=("x-ray", "xray", "underlying stocks", "sector exposure", "एक्स-रे"),
    ),
    "mf_transactions": Place(
        href="/portfolio/mutual-funds/transactions",
        card=None,
        label="Transactions",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_txns", "/portfolio/mutual-funds/transactions"), ("mf_txns_filter", "/portfolio/mutual-funds/transactions")),
        keywords=("transaction", "transactions", "sip history", "लेनदेन"),
    ),
    "mf_overlap": Place(
        href="/portfolio/mutual-funds/overlap",
        card="explore-compare-overlap",
        label="Overlap",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_overlap", "/portfolio/mutual-funds/overlap"), ("mf_overlap_pick", "/portfolio/mutual-funds/overlap")),
        keywords=("overlap", "common stocks", "ओवरलैप"),
    ),
    "tax_gains": Place(
        href="/portfolio/mutual-funds/tax-and-gains",
        card="mf-tax-tab",
        label="Tax & Gains",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_tax_tab", "/portfolio/mutual-funds/tax-and-gains"), ("choose_year", "/portfolio/mutual-funds/tax-and-gains")),
        keywords=("tax", "gains", "capital gain", "ltcg", "stcg", "tax report", "टैक्स", "कर", "लाभ"),
    ),
    "what_if": Place(
        href="/portfolio/mutual-funds/what-if",
        card=None,
        label="What-if",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_what_if", "/portfolio/mutual-funds/what-if"), ("mf_what_if_pick", "/portfolio/mutual-funds/what-if")),
        keywords=("what if", "what-if", "simulate", "exit load"),
    ),
    "vault": Place(
        href="/portfolio/mutual-funds/vault",
        card="vault-row",
        label="Vault",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_vault", "/portfolio/mutual-funds/vault"), ("vault_upload", "/portfolio/mutual-funds/vault")),
        keywords=("vault", "documents", "statements", "वॉल्ट", "दस्तावेज़"),
    ),
    "journal": Place(
        href="/portfolio/mutual-funds/journal",
        card=None,
        label="Journal",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_journal", "/portfolio/mutual-funds/journal"), ("journal_add", "/portfolio/mutual-funds/journal")),
        keywords=("journal", "notes", "जर्नल", "नोट"),
    ),
    "analytics": Place(
        href="/portfolio/mutual-funds/analytics",
        card=None,
        label="Analytics",
        steps=(("mf_nav", "/portfolio/mutual-funds"), ("mf_analytics", "/portfolio/mutual-funds/analytics")),
        keywords=("analytics", "risk", "sharpe", "एनालिटिक्स"),
    ),
    "debt": Place(
        href="/portfolio/debt",
        card=None,
        label="Debt",
        steps=(("portfolio_nav", "/portfolio"), ("debt_nav", "/portfolio/debt")),
        keywords=("debt", "fd", "fixed deposit", "bond", "डेब्ट"),
    ),
    "gold": Place(
        href="/portfolio/gold",
        card=None,
        label="Gold",
        steps=(("portfolio_nav", "/portfolio"), ("gold_nav", "/portfolio/gold")),
        keywords=("gold", "sgb", "सोना"),
    ),
    "gold_add": Place(
        href="/portfolio/gold/add",
        card="gold-add",
        label="Add gold",
        steps=(("gold_nav", "/portfolio/gold"), ("gold_add", "/portfolio/gold/add"), ("gold_save", "/portfolio/gold/add")),
        keywords=("add gold", "new gold", "सोना जोड़", "gold jodo"),
    ),
    "real_estate": Place(
        href="/portfolio/real-estate",
        card=None,
        label="Real Estate",
        steps=(("portfolio_nav", "/portfolio"), ("re_nav", "/portfolio/real-estate")),
        keywords=("real estate", "property", "house", "प्रॉपर्टी", "मकान"),
    ),
    "real_estate_add": Place(
        href="/portfolio/real-estate/add",
        card="property-add",
        label="Add property",
        steps=(("re_nav", "/portfolio/real-estate"), ("re_add", "/portfolio/real-estate/add"), ("re_save", "/portfolio/real-estate/add")),
        keywords=("add property", "new property", "add house", "प्रॉपर्टी जोड़", "property jodo"),
    ),
    "explore": Place(
        href="/explore",
        card=None,
        label="Explore",
        steps=(("explore_nav", "/explore"), ("explore_search", "/explore")),
        keywords=("explore", "discover", "search fund", "खोजें"),
    ),
    "explore_compare": Place(
        href="/explore/compare",
        card="explore-compare-overlap",
        label="Compare funds",
        steps=(("explore_nav", "/explore"), ("explore_compare", "/explore/compare"), ("explore_pick", "/explore/compare")),
        keywords=("compare", "side by side", "तुलना"),
    ),
    "explore_watchlist": Place(
        href="/explore/watchlist",
        card=None,
        label="Watchlist",
        steps=(("explore_nav", "/explore"), ("explore_watchlist", "/explore/watchlist")),
        keywords=("watchlist", "वॉचलिस्ट"),
    ),
    "liabilities": Place(
        href="/liabilities",
        card=None,
        label="Liabilities",
        steps=(("liabilities_nav", "/liabilities"), ("liabilities_list", "/liabilities")),
        keywords=("liabilities", "loan", "loans", "emi", "कर्ज़", "लोन"),
    ),
    "planning": Place(
        href="/planning",
        card=None,
        label="Planning",
        steps=(("planning_nav", "/planning"), ("planning_goals", "/planning")),
        keywords=("planning", "goals", "scenarios", "लक्ष्य", "योजना"),
    ),
    "folio_health": Place(
        href="/profile/folio-health",
        card="profile-folio-health",
        label="Folio health",
        steps=(("profile_nav", "/profile"), ("folio_health", "/profile/folio-health"), ("nominee_check", "/profile/folio-health")),
        keywords=("folio health", "nominee", "kyc", "नॉमिनी", "फ़ोलियो हेल्थ", "nomini"),
    ),
    "data_privacy": Place(
        href="/profile/data-privacy",
        card=None,
        label="Data & privacy",
        steps=(("profile_nav", "/profile"), ("data_privacy", "/profile/data-privacy"), ("privacy_choice", "/profile/data-privacy")),
        keywords=("data & privacy", "data and privacy", "privacy", "consent", "delete account", "delete my", "डेटा और प्राइवेसी", "सहमति", "डिलीट", "खाता हटा"),
        sensitive=True,
    ),
    "profile_personal": Place(
        href="/profile/personal",
        card=None,
        label="Personal details",
        steps=(("profile_nav", "/profile"), ("personal_details", "/profile/personal"), ("contact_update", "/profile/personal")),
        keywords=("phone", "email", "mobile", "personal details", "फ़ोन", "ईमेल", "नंबर बदल"),
        sensitive=True,
    ),
    "profile_family": Place(
        href="/profile/family",
        card=None,
        label="Family",
        steps=(("profile_nav", "/profile"), ("family_page", "/profile/family")),
        keywords=("family", "members", "परिवार", "सदस्य"),
    ),
    "contacts": Place(
        href="/contacts",
        card="contacts-add",
        label="Contacts",
        steps=(("contacts_nav", "/contacts"), ("contacts_add", "/contacts")),
        keywords=("contact", "contacts", "adviser", "distributor", "संपर्क"),
    ),
    "reports": Place(
        href="/profile/documents",
        card=None,
        label="Reports & documents",
        steps=(("profile_nav", "/profile"), ("documents_page", "/profile/documents")),
        keywords=("report", "reports", "documents", "रिपोर्ट"),
    ),
    "import_cas": Place(
        href="/import",
        card=None,
        label="Import CAS",
        steps=(("import_nav", "/import"), ("import_upload", "/import")),
        keywords=("import", "cas", "upload statement", "स्टेटमेंट जोड़"),
    ),
}
