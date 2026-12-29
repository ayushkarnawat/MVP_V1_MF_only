"""Explore sentences. Order is always the page's order, never a ranking of ours. Read common.py first.
Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "explore.find": {"en": ("I found **{count}** funds with that name.",), "hi": ("इस नाम के **{count}** फंड मिले।",)},
    "explore.find.none": {"en": ("I found no fund with that name.",), "hi": ("इस नाम का कोई फंड नहीं मिला।",)},
    "explore.filter": {"en": ("**{count}** funds fit what you asked. They are in the same order as in Explore.",), "hi": ("आपकी शर्तों पर **{count}** फंड आते हैं। क्रम वही है जो Explore में है।",)},
    "explore.filter.none": {"en": ("No fund fits all of that. Try removing one condition.",), "hi": ("इन सब शर्तों पर कोई फंड नहीं आता। एक शर्त हटाकर देखिए।",)},
    "explore.compare": {"en": ("Here are {funds} side by side, with the same dates for each.",), "hi": ("{funds} की तुलना, सबके लिए एक जैसी तारीख़ों पर।",)},
    "explore.similar": {"en": ("**{count}** funds are like {fund}: the same category and a similar size.",), "hi": ("{fund} जैसे **{count}** फंड हैं: वही कैटेगरी और लगभग उतना ही आकार।",)},
    "explore.category": {"en": ("{category} has **{count}** funds. The middle one returned {value} a year over {period}.",), "hi": ("{category} में **{count}** फंड हैं। बीच वाले फंड का {period} का सालाना रिटर्न {value} है।",)},
    "explore.holds_stock": {"en": ("**{count}** funds held {company} on {date}.",), "hi": ("{date} को **{count}** फंड में {company} था।",)},
    "explore.missing.too_new": {"en": ("{fund} is too new for this figure.",), "hi": ("इस आँकड़े के लिए {fund} अभी नया है।",)},
    "explore.missing.not_published": {"en": ("The fund house has not published this for {fund}.",), "hi": ("फंड हाउस ने {fund} के लिए यह प्रकाशित नहीं किया है।",)},
    "explore.category.plain": {"en": ("{category} has **{count}** funds. They are in the same order as in Explore.",), "hi": ("{category} में **{count}** फंड हैं। क्रम एक्सप्लोर वाला ही है।",)},
    "explore.filters_used": {"en": ("I looked for:",), "hi": ("मैंने यह ढूँढा:",)},
    "explore.more": {"en": ("These are the first {shown} of {count}. Explore shows all of them.",), "hi": ("{count} में से पहले {shown} ये हैं। बाकी एक्सप्लोर में हैं।",)},
}
