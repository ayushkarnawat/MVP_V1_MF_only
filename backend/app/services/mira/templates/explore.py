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
    "explore.similar.metrics_not_ready": {"en": ("The figures for similar funds are not ready yet.",), "hi": ("मिलते-जुलते फंड के आँकड़े अभी तैयार नहीं हैं।",)},
    "explore.similar.none": {"en": ("I found no similar fund.",), "hi": ("कोई मिलता-जुलता फंड नहीं मिला।",)},
    "explore.category.none": {"en": ("There is no fund in this category right now.",), "hi": ("इस कैटेगरी में अभी कोई फंड नहीं है।",)},
    "explore.compare.none": {"en": ("I can’t compare these funds.",), "hi": ("इन फंड की तुलना नहीं हो सकी।",)},
    "explore.holds_stock.unknown_isin": {"en": ("I don’t know this company.",), "hi": ("यह कंपनी मुझे नहीं मिली।",)},
    "explore.holds_stock.no_published_holdings": {"en": ("No fund shows this company in its latest published list.",), "hi": ("किसी फंड की सबसे नई सूची में यह कंपनी नहीं है।",)},
    "explore.missing.stale": {"en": ("Explore’s figures are a few days old.",), "hi": ("एक्सप्लोर के आँकड़े कुछ दिन पुराने हैं।",)},
    "explore.holds_stock.each_date": {"en": ("Each fund publishes its list on its own date. The newest one is of {date}.",), "hi": ("हर फंड अपनी सूची अपनी तारीख़ पर निकालता है। सबसे नई {date} की है।",)},
    "explore.missing.overlap_partly": {"en": ("{fund} does not publish every holding, so the overlap may be higher.",), "hi": ("{fund} अपनी हर होल्डिंग नहीं दिखाता, इसलिए मेल ज़्यादा भी हो सकता है।",)},
    "explore.missing.old_figures": {"en": ("The figures for {fund} are a few days old.",), "hi": ("{fund} के आँकड़े कुछ दिन पुराने हैं।",)},
}
