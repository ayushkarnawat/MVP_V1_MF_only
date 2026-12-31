"""Folio health, dates of the data, Journal, Vault, family. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "records.folio_health": {"en": ("**{count}** folios need attention. The most common gap: {gap}.",), "hi": ("**{count}** फ़ोलियो पर ध्यान देना है। सबसे आम कमी: {gap}।",)},
    "records.folio_health.none": {"en": ("Nothing is missing in {who:s} folios.",), "hi": ("{who:ke} फ़ोलियो में कोई कमी नहीं है।",)},
    "records.freshness": {"en": ("Prices are of **{price_date}**. {who:S} statement runs to **{statement_date}**.",), "hi": ("दाम **{price_date}** के हैं। {who:ka} स्टेटमेंट **{statement_date}** तक का है।",)},
    "records.journal": {"en": ("You wrote this on {date}:",), "hi": ("आपने {date} को यह लिखा था:",)},
    "records.journal.none": {"en": ("I found no note about that.",), "hi": ("इस बारे में कोई नोट नहीं मिला।",)},
    "records.journal.check": {"en": ("Your note is quoted, never rewritten.",), "hi": ("आपका नोट जैसा है वैसा ही दिखाया गया है।",)},
    "records.vault": {"en": ("This is in {document}, page {page}:",), "hi": ("यह {document} के पेज {page} पर है:",)},
    "records.vault.none": {"en": ("I found nothing about that in your Vault.",), "hi": ("आपके वॉल्ट में इस बारे में कुछ नहीं मिला।",)},
    "records.vault.scan": {"en": ("{document} is a picture without text, so I can't read it.",), "hi": ("{document} एक तस्वीर है जिसमें पढ़ने लायक टेक्स्ट नहीं है।",)},
    "records.vault.check": {"en": ("Read from the document in your Vault.",), "hi": ("आपके वॉल्ट के दस्तावेज़ से पढ़ा गया।",)},
    "records.family": {"en": ("**{count}** people are in this view. The largest share is {who:s}, {share}.",), "hi": ("यहाँ **{count}** लोग हैं। सबसे बड़ा हिस्सा {who:ka} है, {share}।",)},
    "records.family.plain": {"en": ("**{count}** people are in this view.",), "hi": ("इसमें **{count}** लोग शामिल हैं।",)},
    "records.freshness.each": {"en": ("The last statement date of each person:",), "hi": ("हर व्यक्ति के स्टेटमेंट की आख़िरी तारीख़:",)},
    "records.freshness.none": {"en": ("There is no statement for {who} yet.",), "hi": ("{who:ka} अभी कोई स्टेटमेंट नहीं है।",)},
    "records.folio_health.unknown": {"en": ("**{count}** folios came from a summary statement, which does not show the nominee or KYC.",), "hi": ("**{count}** फ़ोलियो समरी स्टेटमेंट से आए हैं, जिसमें नॉमिनी या KYC नहीं दिखता।",)},
}
