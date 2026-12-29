"""The words of a receipt ("Show the working"). Read common.py first. Wording by Claude, 29 and 30 Dec 2026.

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
    "portfolio.allocation.title": {"en": ("Where the money is",), "hi": ("पैसा कहाँ लगा है",)},
    "portfolio.allocation.formula": {
        "en": ("The present value of each kind of asset, divided by the total on Home.",),
        "hi": ("हर तरह की संपत्ति की आज की रकम को होम की कुल रकम से भाग दिया।",)},
    "portfolio.holdings.title": {"en": ("Your funds",), "hi": ("आपके फंड",)},
    "portfolio.holdings.formula": {
        "en": ("Units of each fund times its latest price.",),
        "hi": ("हर फंड की यूनिट को उसके ताज़ा दाम से गुणा किया।",)},
    "portfolio.movers.title": {"en": ("What moved the most",), "hi": ("सबसे ज़्यादा क्या बदला",)},
    "portfolio.movers.formula": {
        "en": ("Units of each fund times the change between its last two prices.",),
        "hi": ("हर फंड की यूनिट को उसके पिछले दो दामों के फ़र्क़ से गुणा किया।",)},
    "portfolio.money_in_out.title": {"en": ("Money in and out",), "hi": ("लगाया और निकाला गया पैसा",)},
    "portfolio.money_in_out.formula": {
        "en": ("All payments into funds added up, and all money that came out added up. Switches between funds are not counted.",),
        "hi": ("फंड में लगाया गया सारा पैसा जोड़ा, और निकाला गया सारा पैसा अलग से जोड़ा। एक फंड से दूसरे में गया पैसा नहीं गिना।",)},
    "portfolio.benchmark_gap.title": {"en": ("Against the index",), "hi": ("इंडेक्स से तुलना",)},
    "portfolio.benchmark_gap.formula": {
        "en": ("The change of your funds over the period minus the change of the index over the same days. It is not a yearly rate.",),
        "hi": ("उस समय में आपके फंड का बदलाव, उसमें से उन्हीं दिनों का इंडेक्स का बदलाव घटाया। यह सालाना दर नहीं है।",)},
    "fund.facts.title": {"en": ("About the fund",), "hi": ("फंड के बारे में",)},
    "fund.facts.formula": {
        "en": ("Read from the fund house’s published details.",),
        "hi": ("फंड हाउस की प्रकाशित जानकारी से लिया।",)},
    "fund.returns.title": {"en": ("Returns of the fund",), "hi": ("फंड का रिटर्न",)},
    "fund.returns.formula": {
        "en": ("The fund’s price at the end divided by its price at the start, turned into a yearly rate for periods over one year.",),
        "hi": ("आख़िरी दाम को शुरू के दाम से भाग दिया, और एक साल से लंबे समय के लिए सालाना दर निकाली।",)},
    "fund.risk.title": {"en": ("Largest fall",), "hi": ("सबसे बड़ी गिरावट",)},
    "fund.risk.formula": {
        "en": ("The largest drop from a high point to the next low point in the period.",),
        "hi": ("उस समय में सबसे ऊँचे दाम से अगले सबसे निचले दाम तक की सबसे बड़ी गिरावट।",)},
    "fund.holds.title": {"en": ("What the fund holds",), "hi": ("फंड में क्या है",)},
    "fund.holds.formula": {
        "en": ("From the fund’s latest published list of holdings.",),
        "hi": ("फंड की सबसे नई प्रकाशित सूची से।",)},
    "fund.manager.title": {"en": ("Fund manager",), "hi": ("फंड मैनेजर",)},
    "fund.manager.formula": {
        "en": ("From the fund house’s published factsheet.",),
        "hi": ("फंड हाउस की प्रकाशित फ़ैक्टशीट से।",)},
    "fund.costs.title": {"en": ("Yearly cost of the fund",), "hi": ("फंड का सालाना ख़र्च",)},
    "fund.costs.formula": {
        "en": ("The present value times the fund’s yearly cost (expense ratio).",),
        "hi": ("आज की रकम को फंड की सालाना लागत (एक्सपेंस रेशियो) से गुणा किया।",)},
    "fund.changes.title": {"en": ("What changed in the fund",), "hi": ("फंड में क्या बदला",)},
    "fund.changes.formula": {
        "en": ("Two published records of the fund, compared line by line.",),
        "hi": ("फंड के दो प्रकाशित रिकॉर्ड की एक-एक लाइन मिलाई।",)},
    "sips.list.title": {"en": ("Running SIPs",), "hi": ("चालू SIP",)},
    "sips.list.formula": {
        "en": ("Regular payments found in your statements that have not stopped, added up for a month.",),
        "hi": ("आपके स्टेटमेंट में मिली नियमित क़िस्तें, जो बंद नहीं हुईं, एक महीने के लिए जोड़ीं।",)},
    "sips.missed.title": {"en": ("Missed SIP payments",), "hi": ("छूटी हुई SIP क़िस्तें",)},
    "sips.missed.formula": {
        "en": ("Dates on which a payment was due, less the payments found in your statements.",),
        "hi": ("जिन तारीख़ों पर क़िस्त जानी थी, उनमें से स्टेटमेंट में मिली क़िस्तें घटाईं।",)},
    "sips.history.title": {"en": ("SIP payments so far",), "hi": ("अब तक की SIP क़िस्तें",)},
    "sips.history.formula": {
        "en": ("All SIP payments in your statements, added up. Payments that were sent back are not counted.",),
        "hi": ("आपके स्टेटमेंट की सारी SIP क़िस्तें जोड़ीं। वापस हुई क़िस्तें नहीं गिनीं।",)},
    "sips.find_transaction.title": {"en": ("Transactions found",), "hi": ("मिले हुए लेन-देन",)},
    "sips.find_transaction.formula": {
        "en": ("Transactions in your statements that match the fund, the month and the amount.",),
        "hi": ("आपके स्टेटमेंट के वे लेन-देन जो फंड, महीने और रकम से मिलते हैं।",)},
    "sips.payouts.title": {"en": ("Dividends paid out",), "hi": ("मिला हुआ डिविडेंड",)},
    "sips.payouts.formula": {
        "en": ("Dividends that came to your bank, added up. Dividends that bought more units are not counted.",),
        "hi": ("बैंक में आया डिविडेंड जोड़ा। जिस डिविडेंड से और यूनिट ख़रीदी गईं, वह नहीं गिना।",)},
    "overlap.two_funds.title": {"en": ("What two funds share",), "hi": ("दो फंड में एक जैसा क्या है",)},
    "overlap.two_funds.formula": {
        "en": ("For each share that both funds hold, the smaller of the two weights, added up.",),
        "hi": ("जो शेयर दोनों फंड में हैं, उनके दो हिस्सों में से छोटा हिस्सा लेकर जोड़ा।",)},
    "overlap.all_funds.title": {"en": ("Funds that share the most",), "hi": ("सबसे ज़्यादा एक जैसे फंड",)},
    "overlap.all_funds.formula": {
        "en": ("Every two of your funds compared: for each share that both hold, the smaller of the two weights, added up.",),
        "hi": ("आपके हर दो फंड मिलाए: जो शेयर दोनों में हैं, उनके दो हिस्सों में से छोटा हिस्सा लेकर जोड़ा।",)},
    "overlap.sector.title": {"en": ("Money in each sector",), "hi": ("हर सेक्टर में पैसा",)},
    "overlap.sector.formula": {
        "en": ("Each fund’s present value times the weight of the sector in it, added up over all funds.",),
        "hi": ("हर फंड की आज की रकम को उसमें सेक्टर के हिस्से से गुणा किया और सब फंड का जोड़ लिया।",)},
    "overlap.stock.title": {"en": ("Money in one company",), "hi": ("एक कंपनी में पैसा",)},
    "overlap.stock.formula": {
        "en": ("Each fund’s present value times the weight of the company in it, added up over all funds.",),
        "hi": ("हर फंड की आज की रकम को उसमें कंपनी के हिस्से से गुणा किया और सब फंड का जोड़ लिया।",)},
    "costs.regular_vs_direct.title": {"en": ("Regular and direct plans",), "hi": ("रेगुलर और डायरेक्ट प्लान",)},
    "costs.regular_vs_direct.formula": {
        "en": ("Your present value times the difference between the yearly costs of the two plans.",),
        "hi": ("आपकी आज की रकम को दोनों प्लान की सालाना लागत के फ़र्क़ से गुणा किया।",)},
    "costs.expense.title": {"en": ("Yearly cost of your funds",), "hi": ("आपके फंड का सालाना ख़र्च",)},
    "costs.expense.formula": {
        "en": ("Each fund’s present value times its yearly cost (expense ratio), added up.",),
        "hi": ("हर फंड की आज की रकम को उसकी सालाना लागत (एक्सपेंस रेशियो) से गुणा किया और जोड़ा।",)},
    "costs.exit_load_today.title": {"en": ("Exit load today",), "hi": ("आज का एग्ज़िट लोड",)},
    "costs.exit_load_today.formula": {
        "en": ("Oldest units first: the value of each lot times the exit load that applies to its age.",),
        "hi": ("सबसे पुरानी यूनिट पहले: हर लॉट की रकम को उसकी उम्र पर लगने वाले एग्ज़िट लोड से गुणा किया।",)},
    "tax.gains_this_year.title": {"en": ("Estimated tax this year",), "hi": ("इस साल का अनुमानित टैक्स",)},
    "tax.gains_this_year.formula": {
        "en": ("Gains already taken in the financial year, less the tax-free part, times the tax rates of the sale dates. An estimate.",),
        "hi": ("वित्तीय वर्ष में लिए जा चुके मुनाफ़े में से टैक्स-मुक्त हिस्सा घटाया और बिक्री की तारीख़ की दरें लगाईं। यह अनुमान है।",)},
    "tax.allowance_left.title": {"en": ("Tax-free gains left",), "hi": ("बचा हुआ टैक्स-मुक्त मुनाफ़ा",)},
    "tax.allowance_left.formula": {
        "en": ("The yearly tax-free limit on long-term equity gains, less the gains already taken this financial year. Each person has their own limit.",),
        "hi": ("इक्विटी के लंबे समय के मुनाफ़े की सालाना टैक्स-मुक्त सीमा में से इस वित्तीय वर्ष का लिया हुआ मुनाफ़ा घटाया। हर व्यक्ति की अपनी सीमा होती है।",)},
    "tax.lots.title": {"en": ("Your purchase lots",), "hi": ("आपकी ख़रीद के लॉट",)},
    "tax.lots.formula": {
        "en": ("Each purchase is one lot. Sales use up the oldest units first; what is left is shown.",),
        "hi": ("हर ख़रीद एक लॉट है। बिक्री में सबसे पुरानी यूनिट पहले जाती हैं; जो बचीं वे दिखाई गई हैं।",)},
    "tax.turning_long_term.title": {"en": ("Turning long-term soon",), "hi": ("जल्द ही लंबे समय के होने वाले",)},
    "tax.turning_long_term.formula": {
        "en": ("The purchase date plus the holding time that the tax rule asks for.",),
        "hi": ("ख़रीद की तारीख़ में टैक्स नियम का ज़रूरी समय जोड़ा।",)},
    "tax.sale_what_if.title": {"en": ("If you sold",), "hi": ("अगर आप बेचते",)},
    "tax.sale_what_if.formula": {
        "en": ("The amount of the sale, less exit load and estimated tax, oldest units first. Nothing is sold.",),
        "hi": ("बिक्री की रकम में से एग्ज़िट लोड और अनुमानित टैक्स घटाया, सबसे पुरानी यूनिट पहले। कुछ भी बेचा नहीं गया।",)},
    "tax.report.title": {"en": ("Figures of the tax report",), "hi": ("टैक्स रिपोर्ट के आँकड़े",)},
    "tax.report.formula": {
        "en": ("Gains from the year’s sales, split by how long the units were held.",),
        "hi": ("साल की बिक्री का मुनाफ़ा, इस हिसाब से बाँटा कि यूनिट कितने समय रखी गईं।",)},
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
    "figure.allocation_total": {"en": ("Total",), "hi": ("कुल",)},
    "figure.allocation_value": {"en": ("Value",), "hi": ("रकम",)},
    "figure.allowance_left": {"en": ("Tax-free part left",), "hi": ("बचा हुआ टैक्स-मुक्त हिस्सा",)},
    "figure.allowance_limit": {"en": ("Yearly tax-free limit",), "hi": ("सालाना टैक्स-मुक्त सीमा",)},
    "figure.annual_cost": {"en": ("Cost in a year",), "hi": ("एक साल का ख़र्च",)},
    "figure.benchmark_period_pct": {"en": ("Index over the period",), "hi": ("उस समय में इंडेक्स",)},
    "figure.benchmark_return_pct": {"en": ("Index",), "hi": ("इंडेक्स",)},
    "figure.category": {"en": ("Category",), "hi": ("कैटेगरी",)},
    "figure.change_count": {"en": ("Changes",), "hi": ("बदलाव",)},
    "figure.estimated_tax": {"en": ("Estimated tax",), "hi": ("अनुमानित टैक्स",)},
    "figure.exit_load": {"en": ("Exit load",), "hi": ("एग्ज़िट लोड",)},
    "figure.expense": {"en": ("Expense ratio",), "hi": ("एक्सपेंस रेशियो",)},
    "figure.fall": {"en": ("Largest fall",), "hi": ("सबसे बड़ी गिरावट",)},
    "figure.fund_b": {"en": ("Second fund",), "hi": ("दूसरा फंड",)},
    "figure.fund_count": {"en": ("Number of funds",), "hi": ("कितने फंड",)},
    "figure.gap": {"en": ("Difference",), "hi": ("फ़र्क़",)},
    "figure.holding_value": {"en": ("Value",), "hi": ("रकम",)},
    "figure.house": {"en": ("Fund house",), "hi": ("फंड हाउस",)},
    "figure.installments": {"en": ("Payments",), "hi": ("क़िस्तें",)},
    "figure.long_term_date": {"en": ("Long-term from",), "hi": ("लंबे समय का कब से",)},
    "figure.lot_cost": {"en": ("Cost",), "hi": ("लागत",)},
    "figure.lot_count": {"en": ("Lots",), "hi": ("लॉट",)},
    "figure.lot_units": {"en": ("Units",), "hi": ("यूनिट",)},
    "figure.manager": {"en": ("Manager",), "hi": ("मैनेजर",)},
    "figure.missed_count": {"en": ("Missed payments",), "hi": ("छूटी हुई क़िस्तें",)},
    "figure.mover_change": {"en": ("Change",), "hi": ("बदलाव",)},
    "figure.name": {"en": ("Name",), "hi": ("नाम",)},
    "figure.next_due": {"en": ("Next payment",), "hi": ("अगली क़िस्त",)},
    "figure.overlap_share": {"en": ("In common",), "hi": ("एक जैसा हिस्सा",)},
    "figure.payment_date": {"en": ("Date",), "hi": ("तारीख़",)},
    "figure.payout_total": {"en": ("Dividends paid out",), "hi": ("मिला हुआ डिविडेंड",)},
    "figure.portfolio_period_pct": {"en": ("Your funds over the period",), "hi": ("उस समय में आपके फंड",)},
    "figure.purchase_date": {"en": ("Bought on",), "hi": ("ख़रीद की तारीख़",)},
    "figure.put_in": {"en": ("Put in",), "hi": ("लगाया",)},
    "figure.realised_lt": {"en": ("Long-term gains taken",), "hi": ("लिया हुआ लंबे समय का मुनाफ़ा",)},
    "figure.realised_st": {"en": ("Short-term gains taken",), "hi": ("लिया हुआ कम समय का मुनाफ़ा",)},
    "figure.receive": {"en": ("You would receive",), "hi": ("आपको मिलते",)},
    "figure.return_pct": {"en": ("Return",), "hi": ("रिटर्न",)},
    "figure.sale_value": {"en": ("Amount of the sale",), "hi": ("बिक्री की रकम",)},
    "figure.sector_amount": {"en": ("In this sector",), "hi": ("इस सेक्टर में",)},
    "figure.sector_share": {"en": ("Share",), "hi": ("हिस्सा",)},
    "figure.share": {"en": ("Share",), "hi": ("हिस्सा",)},
    "figure.sip_amount": {"en": ("SIP payment",), "hi": ("SIP क़िस्त",)},
    "figure.sip_count": {"en": ("Running SIPs",), "hi": ("चालू SIP",)},
    "figure.sip_invested": {"en": ("Paid in through SIPs",), "hi": ("SIP से लगाया",)},
    "figure.sip_monthly": {"en": ("In a month",), "hi": ("एक महीने में",)},
    "figure.stock_amount": {"en": ("In this company",), "hi": ("इस कंपनी में",)},
    "figure.stock_count": {"en": ("Shares and bonds",), "hi": ("शेयर और बॉन्ड",)},
    "figure.stock_share": {"en": ("Share",), "hi": ("हिस्सा",)},
    "figure.taken_out": {"en": ("Taken out",), "hi": ("निकाला",)},
    "figure.tax": {"en": ("Estimated tax",), "hi": ("अनुमानित टैक्स",)},
    "figure.transaction_amount": {"en": ("Amount",), "hi": ("रकम",)},
    "figure.transaction_count": {"en": ("Transactions",), "hi": ("लेन-देन",)},
    "figure.transaction_type": {"en": ("Kind",), "hi": ("प्रकार",)},
    "date.nav": {"en": ("Prices of",), "hi": ("दाम की तारीख़",)},
    "date.holdings": {"en": ("Holdings of",), "hi": ("होल्डिंग की तारीख़",)},
    "date.reference": {"en": ("Costs as of",), "hi": ("लागत की तारीख़",)},
    "date.tax": {"en": ("Tax rules as of",), "hi": ("टैक्स नियम की तारीख़",)},
}
