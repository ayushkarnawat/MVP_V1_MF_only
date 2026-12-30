"""SIP and transaction sentences. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "sips.list": {
        "en": ("{who:S} running SIPs: **{count}**, adding up to **{total}** a month.", "**{total}** goes into {who:s} {count} SIPs every month.", "{who:S} SIPs: **{count}** running, {total} a month in all."),
        "hi": ("{who:ki} चालू SIP: **{count}**, महीने में कुल **{total}**।", "हर महीने **{total}**, {who:ki} {count} SIP में जाते हैं।", "{who:ki} **{count}** SIP चल रही हैं, महीने में कुल {total}।")},
    "sips.list.none": {"en": ("I see no running SIP for {who} in the statements.",), "hi": ("स्टेटमेंट में {who:ki} कोई चालू SIP नहीं दिखी।",)},
    "sips.missed": {
        "en": ("**{count}** SIP payments did not arrive in {period}.", "In {period}, **{count}** SIP payments are missing.", "I found **{count}** missed SIP payments in {period}."),
        "hi": ("{period} में SIP की **{count}** किस्तें नहीं आईं।", "{period} में **{count}** SIP किस्तें नहीं दिखीं।", "{period} में SIP की **{count}** किस्तें छूटी हैं।")},
    "sips.missed.none": {"en": ("Every SIP payment in {period} arrived.",), "hi": ("{period} में SIP की हर किस्त आई।",)},
    "sips.history": {
        "en": ("**{installments}** payments into {fund} so far, {invested} in all. They are worth **{value}** today.", "{invested} went into {fund} in **{installments}** payments. Today that is **{value}**.", "So far: **{installments}** payments, {invested} put into {fund}, worth **{value}** now."),
        "hi": ("{fund} में अब तक **{installments}** किस्तें गईं, कुल {invested}। आज इनकी कीमत **{value}** है।", "**{installments}** किस्तों में {invested} {fund} में गए। आज यह **{value}** है।", "अब तक: **{installments}** किस्तें, {fund} में {invested}, आज की कीमत **{value}**।")},
    "sips.find_transaction": {"en": ("I found **{count}** transactions that match.",), "hi": ("ऐसे **{count}** लेन-देन मिले।",)},
    "sips.find_transaction.none": {"en": ("No transaction matches that.",), "hi": ("ऐसा कोई लेन-देन नहीं मिला।",)},
    "sips.payouts": {"en": ("{who:S} funds paid out **{total}** in {period}.",), "hi": ("{period} में {who:ke} फंड से **{total}** की अदायगी हुई।",)},
    "sips.payouts.none": {"en": ("No payouts in {period}.",), "hi": ("{period} में कोई अदायगी नहीं हुई।",)},
    "sips.missing": {"en": ("The statement ends on {date}. Anything after that is not here yet.",), "hi": ("स्टेटमेंट {date} तक का है। उसके बाद का अभी यहाँ नहीं है।",)},
    "sips.missed.not_covered": {"en": ("The statement ends on {date}, so I can’t say yet whether every SIP payment in {period} arrived.",), "hi": ("स्टेटमेंट {date} तक का है, इसलिए अभी नहीं कह सकती कि {period} की हर SIP क़िस्त पहुँची या नहीं।",)},
    "sips.missed.so_far": {"en": ("**{count}** SIP payments did not arrive so far.",), "hi": ("अब तक **{count}** SIP क़िस्तें नहीं पहुँचीं।",)},
    "sips.history.plain": {"en": ("**{installments}** payments into {fund} so far, {invested} in all.",), "hi": ("{fund} में अब तक **{installments}** क़िस्तें, कुल {invested}।",)},
    "sips.history.all": {"en": ("**{installments}** SIP payments so far, {invested} in all.",), "hi": ("अब तक **{installments}** SIP क़िस्तें, कुल {invested}।",)},
    "sips.payouts.so_far": {"en": ("{who:S} funds have paid out **{total}** so far.",), "hi": ("{who:ke} फंड से अब तक **{total}** मिले हैं।",)},
    "sips.missed.none_so_far": {"en": ("No SIP payment has been missed so far.",), "hi": ("अब तक SIP की कोई क़िस्त नहीं छूटी।",)},
    "sips.missed.not_due": {"en": ("No SIP payment was due in {period}.",), "hi": ("{period} में SIP की कोई क़िस्त नहीं थी।",)},
}
