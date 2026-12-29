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
}
