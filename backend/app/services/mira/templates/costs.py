"""Cost sentences. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "costs.regular_vs_direct": {
        "en": ("The regular plans here cost about **{extra}** a year more than the direct plans of the same funds.", "Regular instead of direct plans: about **{extra}** more in costs each year.", "The same funds in direct plans would cost about **{extra}** less a year."),
        "hi": ("यहाँ के रेगुलर प्लान, इन्हीं फंड के डायरेक्ट प्लान से साल में लगभग **{extra}** महँगे हैं।", "डायरेक्ट की जगह रेगुलर प्लान: हर साल लगभग **{extra}** ज़्यादा ख़र्च।", "इन्हीं फंड के डायरेक्ट प्लान में साल का ख़र्च लगभग **{extra}** कम होता।")},
    "costs.regular_vs_direct.none": {"en": ("All of {who:s} funds are direct plans.",), "hi": ("{who:ke} सभी फंड डायरेक्ट प्लान हैं।",)},
    "costs.regular_vs_direct.note": {"en": ("A regular plan pays the distributor who helps you. Moving can cost exit load and tax.",), "hi": ("रेगुलर प्लान में मदद करने वाले डिस्ट्रीब्यूटर का कमीशन होता है। बदलने पर एग्ज़िट लोड और टैक्स लग सकता है।",)},
    "costs.expense": {"en": ("{who:S} funds cost about **{rupees}** a year, or {share} of the money.",), "hi": ("{who:ke} फंड का ख़र्च साल में लगभग **{rupees}** है, यानी रकम का {share}।",)},
    "costs.exit_load_today": {"en": ("Taking {amount} out of {fund} today would cost **{load}** in exit load.",), "hi": ("आज {fund} से {amount} निकालने पर **{load}** एग्ज़िट लोड लगेगा।",)},
    "costs.exit_load_today.none": {"en": ("No exit load on {amount} from {fund} today.",), "hi": ("आज {fund} से {amount} निकालने पर कोई एग्ज़िट लोड नहीं है।",)},
    "costs.exit_load_today.unknown": {"en": ("I don't have the exit load of {fund}, so I can't say it is zero.",), "hi": ("मेरे पास {fund} का एग्ज़िट लोड नहीं है, इसलिए इसे शून्य नहीं कह सकती।",)},
    "costs.missing": {"en": ("No cost figure for these years: {years}.",), "hi": ("इन सालों के ख़र्च का आँकड़ा नहीं है: {years}।",)},
    "costs.exit_load_today.too_much": {"en": ("That is more than the {value} held in {fund}.",), "hi": ("{fund} में {value} ही हैं। यह रकम उससे ज़्यादा है।",)},
    "costs.exit_load_today.locked": {"en": ("{fund} is still locked in for this amount.",), "hi": ("इतनी रकम के लिए {fund} अभी लॉक है।",)},
    "costs.exit_load_today.pick_person": {"en": ("Exit load depends on the person. Whose units do you mean?",), "hi": ("एग्ज़िट लोड हर व्यक्ति के लिए अलग होता है। आप किनकी यूनिट के बारे में पूछ रहे हैं?",)},
}
