"""Gold, property, debt and dates. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "assets.gold": {
        "en": ("{who:S} gold is worth about **{value}** at the rate of {date}.", "Gold held by {who}: about **{value}**, at the rate of {date}.", "At the rate of {date}, {who:s} gold comes to about **{value}**."),
        "hi": ("{date} के भाव पर {who:ke} सोने की कीमत लगभग **{value}** है।", "{who:ka} सोना: {date} के भाव पर लगभग **{value}**।", "{date} के भाव पर {who:ka} सोना लगभग **{value}** का है।")},
    "assets.property": {"en": ("{who:S} property is estimated at **{value}**. {owed} is still owed on it.",), "hi": ("{who:ki} प्रॉपर्टी का अनुमान **{value}** है। इस पर {owed} का लोन बाकी है।",)},
    "assets.property.no_loan": {"en": ("{who:S} property is estimated at **{value}**, with no loan on it.",), "hi": ("{who:ki} प्रॉपर्टी का अनुमान **{value}** है, और इस पर कोई लोन नहीं है।",)},
    "assets.debt": {"en": ("{who:S} money in debt funds: **{value}**, or {share}.",), "hi": ("डेट फंड में {who:ka} पैसा: **{value}**, यानी {share}।",)},
    "assets.maturity": {"en": ("Next to mature: {item} on **{date}**, {value}.",), "hi": ("अगली मैच्योरिटी: {item}, **{date}** को, {value}।",)},
    "assets.maturity.none": {"en": ("Nothing matures in the next 12 months.",), "hi": ("अगले 12 महीनों में कुछ मैच्योर नहीं हो रहा।",)},
    "assets.missing": {"en": ("One thing is missing for {item}: {field}.",), "hi": ("{item} के लिए एक जानकारी बाकी है: {field}।",)},
    "assets.missing.none": {"en": ("Nothing is missing in {who:s} records.",), "hi": ("{who:ke} रिकॉर्ड में कुछ बाकी नहीं है।",)},
    "assets.gold.stale": {"en": ("The gold rate is from {date}, so this may be off by now.",), "hi": ("सोने का दाम {date} का है, इसलिए अब इसमें फ़र्क़ हो सकता है।",)},
    "assets.gold.no_rate": {"en": ("I have no gold rate for this, so I can’t give its value.",), "hi": ("इसके लिए सोने का दाम नहीं है, इसलिए कीमत नहीं बता सकती।",)},
    "assets.property.partly": {"en": ("{item} has no value yet, so it is not counted.",), "hi": ("{item} की कीमत अभी नहीं भरी है, इसलिए उसे नहीं गिना।",)},
    "assets.property.value": {"en": ("{who:S} property is estimated at **{value}**. Loans are not taken off.",), "hi": ("{who:ki} प्रॉपर्टी की अनुमानित कीमत **{value}** है। लोन नहीं घटाया है।",)},
    "assets.maturity.value_note": {"en": ("The value is today’s, not what you will get on that date.",), "hi": ("यह आज की रकम है, उस तारीख़ को मिलने वाली नहीं।",)},
    "assets.missing.many": {"en": ("**{count}** things are missing in {who:s} records.",), "hi": ("{who:ke} रिकॉर्ड में **{count}** चीज़ें बाकी हैं।",)},
    "assets.gold.none": {"en": ("I have no gold saved for {who} yet.",), "hi": ("{who:ka} कोई सोना अभी दर्ज नहीं है।",)},
    "assets.gold.partly": {"en": ("I have no gold rate for {item}, so it is not counted.",), "hi": ("{item} के लिए सोने का दाम नहीं है, इसलिए उसे नहीं गिना।",)},
    "assets.property.none": {"en": ("I have no property saved for {who} yet.",), "hi": ("{who:ki} कोई प्रॉपर्टी अभी दर्ज नहीं है।",)},
    "assets.debt.none": {"en": ("{who:S} money is not in any debt fund.",), "hi": ("{who:ka} पैसा किसी डेट फंड में नहीं है।",)},
    "assets.debt.partly": {"en": ("{item} has no price yet, so it is not counted.",), "hi": ("{item} का दाम अभी नहीं है, इसलिए उसे नहीं गिना।",)},
    "assets.missing.nothing_to_check": {"en": ("There is no gold or property saved for {who} yet, so there was nothing to check.",), "hi": ("{who:ka} कोई सोना या प्रॉपर्टी अभी दर्ज नहीं है, इसलिए जाँचने को कुछ नहीं था।",)},
    "assets.maturity.no_value": {"en": ("Next to mature: {item} on **{date}**. I don’t have its value.",), "hi": ("अगली मैच्योरिटी: {item}, **{date}** को। इसकी कीमत मेरे पास नहीं है।",)},
}
