"""The words of a receipt ("Show the working"). Read common.py first. Wording by Claude, 29 Dec 2026.

<skill key>.title and <skill key>.formula for every skill, figure.<key> for every figure, date.<key> for every data date.
A new skill needs its lines here; tests/services/mira/test_receipts.py lists what is missing.
"""

TEXTS = {
    "portfolio.total_value.title": {"en": ("Total value",), "hi": ("कुल रकम",)},
    "portfolio.total_value.formula": {
        "en": ("Units of every fund times its latest price, added up. This is the total on Home.",),
        "hi": ("हर फंड की यूनिट को उसके ताज़ा दाम से गुणा किया और सबको जोड़ा। होम पर यही कुल रकम है।",)},
    "portfolio.change_explained.title": {"en": ("What changed",), "hi": ("क्या बदला",)},
    "portfolio.change_explained.formula": {
        "en": ("Value on the last day minus value on the first day. New money is what went in, less what came out. The market is the change in prices.",),
        "hi": ("आख़िरी दिन की रकम में से पहले दिन की रकम घटाई। नया पैसा यानी जो लगाया गया, उसमें से जो निकाला गया वह घटाकर। बाज़ार यानी दाम का बदलाव।",)},
    "portfolio.returns.title": {"en": ("Returns",), "hi": ("रिटर्न",)},
    "portfolio.returns.formula": {
        "en": ("A yearly return that counts when each rupee went in and came out (XIRR).",),
        "hi": ("सालाना रिटर्न, जो देखता है कि हर रुपया कब लगा और कब निकला (XIRR)।",)},
    "figure.total": {"en": ("Total",), "hi": ("कुल",)},
    "figure.since": {"en": ("Counted from",), "hi": ("गिनती की शुरुआत",)},
    "figure.new_money": {"en": ("New money, less money taken out",), "hi": ("नया पैसा, निकाला गया पैसा घटाकर",)},
    "figure.market": {"en": ("From the market",), "hi": ("बाज़ार से",)},
    "figure.moving": {"en": ("Switches still on the way",), "hi": ("स्विच, जो अभी पूरे नहीं हुए",)},
    "figure.other": {"en": ("Other: gifts, bonus units, and price differences on the day you bought",), "hi": ("बाकी: उपहार, बोनस यूनिट और खरीद के दिन के दाम का अंतर",)},
    "figure.total_change": {"en": ("Total change",), "hi": ("कुल बदलाव",)},
    "figure.lifetime_xirr": {"en": ("Yearly return on all money so far",), "hi": ("अब तक के सारे पैसे पर सालाना रिटर्न",)},
    "figure.current_holdings_xirr": {"en": ("Yearly return on the funds held now",), "hi": ("अभी के फंड पर सालाना रिटर्न",)},
    "figure.lifetime_since_purchase": {"en": ("Return so far on all money",), "hi": ("सारे पैसे पर अब तक का रिटर्न",)},
    "figure.current_holdings_since_purchase": {"en": ("Return so far on the funds held now",), "hi": ("अभी के फंड पर अब तक का रिटर्न",)},
    "date.nav": {"en": ("Prices of",), "hi": ("दाम की तारीख़",)},
}
