"""Overlap sentences. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "overlap.two_funds": {
        "en": ("{fund} and {fund_b} share **{share}** of their holdings.", "**{share}** of what {fund} and {fund_b} hold is the same.", "The overlap between {fund} and {fund_b} is **{share}**."),
        "hi": ("{fund} और {fund_b} की **{share}** होल्डिंग एक जैसी है।", "{fund} और {fund_b} में **{share}** हिस्सा एक जैसा है।", "{fund} और {fund_b} के बीच **{share}** समानता है।")},
    "overlap.all_funds": {"en": ("{fund} and {fund_b} repeat each other the most, **{share}**.",), "hi": ("सबसे ज़्यादा समानता {fund} और {fund_b} में है, **{share}**।",)},
    "overlap.sector": {"en": ("{who:S} money in {sector}: **{amount}**, or {share}.",), "hi": ("{sector} में {who:ka} पैसा: **{amount}**, यानी {share}।",)},
    "overlap.stock": {"en": ("{who:S} money in {company}, through {count} funds: **{amount}**, or {share}.",), "hi": ("{company} में {count} फंड के रास्ते {who:ka} पैसा: **{amount}**, यानी {share}।",)},
    "overlap.stock.none": {"en": ("None of {who:s} funds held {company} on {date}.",), "hi": ("{date} को {who:ke} किसी फंड में {company} नहीं था।",)},
    "overlap.note": {"en": ("Overlap only shows shared stocks. It does not say which fund is better.",), "hi": ("समानता सिर्फ़ एक जैसे शेयर दिखाती है। यह नहीं बताती कि कौन सा फंड बेहतर है।",)},
    "overlap.source": {"en": ("From holdings files of {date}.",), "hi": ("{date} की होल्डिंग फ़ाइलों से।",)},
    "overlap.missing": {"en": ("I could read {share} of the holdings. The rest is not counted.",), "hi": ("मैं {share} होल्डिंग पढ़ सकी। बाकी इसमें नहीं गिनी गई।",)},
}
