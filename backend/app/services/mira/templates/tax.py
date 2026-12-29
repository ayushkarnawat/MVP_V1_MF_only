"""Tax sentences. Rates are never written here: they come from the app's tax rules. Read common.py first.
Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "tax.gains_this_year": {
        "en": ("Estimated tax for {who} in {year}: **{tax}**.", "For {year}, {who:s} estimated tax is **{tax}**.", "So far in {year}, the estimate for {who} is **{tax}**."),
        "hi": ("{year} में {who:ka} अनुमानित टैक्स: **{tax}**।", "{year} के लिए {who:ka} अनुमानित टैक्स **{tax}** है।", "{year} में अब तक {who:ka} अनुमान **{tax}** है।")},
    "tax.gains_this_year.none": {"en": ("Nothing was sold in {year}, so there is no tax on gains.",), "hi": ("{year} में कुछ नहीं बेचा गया, इसलिए मुनाफ़े पर टैक्स नहीं है।",)},
    "tax.allowance_left": {
        "en": ("**{left}** of {who:s} {limit} tax-free allowance for {year} is unused.", "{who:S} unused tax-free allowance for {year} is **{left}** out of {limit}.", "Of the {limit} tax-free allowance for {year}, **{left}** is still there for {who}."),
        "hi": ("{year} की {limit} की टैक्स-फ़्री सीमा में से {who:ke} **{left}** बाकी हैं।", "{year} में {who:ki} बची हुई टैक्स-फ़्री सीमा {limit} में से **{left}** है।", "{year} की {limit} की टैक्स-फ़्री सीमा में {who:ke} **{left}** अभी बचे हैं।")},
    "tax.lots": {"en": ("{who:S} units of {fund} were bought in **{count}** lots.",), "hi": ("{who:ke} {fund} के यूनिट **{count}** बार में खरीदे गए।",)},
    "tax.turning_long_term": {"en": ("**{count}** lots turn long term by {date}.",), "hi": ("{date} तक **{count}** लॉट लॉन्ग टर्म हो जाएँगे।",)},
    "tax.turning_long_term.none": {"en": ("No lot turns long term by {date}.",), "hi": ("{date} तक कोई लॉट लॉन्ग टर्म नहीं होगा।",)},
    "tax.sale_what_if": {
        "en": ("If {amount} is taken out, about **{receive}** would reach {who}, after {tax} tax and {load} exit load.", "Of {amount}, about **{receive}** would reach {who}. Tax {tax}, exit load {load}.", "Taking out {amount}: tax {tax}, exit load {load}, about **{receive}** in hand for {who}."),
        "hi": ("{amount} निकालें तो {tax} टैक्स और {load} एग्ज़िट लोड के बाद {who:ke} हाथ में लगभग **{receive}** आएँगे।", "{amount} में से {who:ko} लगभग **{receive}** मिलेंगे। टैक्स {tax}, एग्ज़िट लोड {load}।", "{amount} निकालने पर: टैक्स {tax}, एग्ज़िट लोड {load}, {who:ke} हाथ में लगभग **{receive}**।")},
    "tax.report": {"en": ("The tax report for {year} is ready to make.",), "hi": ("{year} की टैक्स रिपोर्ट बनाई जा सकती है।",)},
    "tax.missing": {"en": ("Not included: {items}.",), "hi": ("इसमें शामिल नहीं: {items}।",)},
}
