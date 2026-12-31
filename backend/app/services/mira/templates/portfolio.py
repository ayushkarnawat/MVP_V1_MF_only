"""Portfolio sentences. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "portfolio.total_value": {
        "en": ("{who:S} total is **{total}**.", "{who:S} money adds up to **{total}** today.", "Today {who:s} total stands at **{total}**."),
        "hi": ("{who:ki} कुल रकम **{total}** है।", "आज {who:ka} कुल पैसा **{total}** है।", "आज की तारीख़ में {who:ki} कुल रकम **{total}** है।")},
    "portfolio.change_explained.up": {
        "en": ("{who:S} total is up **{change}** since {since}.", "Since {since}, {who:s} total has grown by **{change}**.", "{who:S} total rose by **{change}** after {since}."),
        "hi": ("{since} से {who:ki} कुल रकम **{change}** बढ़ी है।", "{since} के बाद {who:ki} कुल रकम में **{change}** जुड़े हैं।", "{since} से अब तक {who:ki} कुल रकम **{change}** ऊपर है।")},
    "portfolio.change_explained.down": {
        "en": ("{who:S} total is down **{change}** since {since}.", "Since {since}, {who:s} total has come down by **{change}**.", "{who:S} total fell by **{change}** after {since}."),
        "hi": ("{since} से {who:ki} कुल रकम **{change}** घटी है।", "{since} के बाद {who:ki} कुल रकम **{change}** कम हुई है।", "{since} से अब तक {who:ki} कुल रकम **{change}** नीचे है।")},
    "portfolio.change_explained.flat": {"en": ("{who:S} total has hardly moved since {since}.",), "hi": ("{since} से {who:ki} कुल रकम लगभग वही है।",)},
    "row.new_money": {"en": ("New money",), "hi": ("नया पैसा",)},
    "row.market": {"en": ("Market",), "hi": ("बाज़ार से",)},
    "row.total_today": {"en": ("Total today",), "hi": ("आज कुल",)},
    "portfolio.returns": {
        "en": ("{who:S} money has earned **{xirr}** a year since {since}.", "Since {since}, {who:s} return is **{xirr}** a year.", "Counting when each rupee went in, {who:s} return is **{xirr}** a year since {since}."),
        "hi": ("{since} से {who:ke} पैसे पर सालाना **{xirr}** का रिटर्न मिला है।", "{since} से {who:ka} सालाना रिटर्न **{xirr}** है।", "हर रुपया कब लगा, यह गिनकर {since} से {who:ka} सालाना रिटर्न **{xirr}** है।")},
    "portfolio.returns.too_new": {"en": ("{who:S} money has been in for less than a year, so a yearly return would mislead. The gain so far is **{gain}**.",), "hi": ("{who:ka} पैसा एक साल से कम समय से लगा है, इसलिए सालाना रिटर्न सही तस्वीर नहीं देगा। अब तक का फ़ायदा **{gain}** है।",)},
    "portfolio.allocation": {
        "en": ("The largest part of {who:s} money is in {largest}, **{share}**.", "**{share}** of {who:s} money is in {largest}. That is the largest part.", "{who:S} money is mostly spread like this. {largest} comes first with **{share}**."),
        "hi": ("{who:ke} पैसे का सबसे बड़ा हिस्सा {largest} में है, **{share}**।", "{who:ke} पैसे का **{share}** {largest} में है। यही सबसे बड़ा हिस्सा है।", "{who:ka} पैसा इस तरह बँटा है। सबसे पहले {largest}, **{share}**।")},
    "portfolio.holdings": {
        "en": ("{who:S} money is in **{count}** funds. {largest} is the largest.", "There are **{count}** funds in {who:s} portfolio. The largest is {largest}.", "**{count}** funds make up {who:s} portfolio, with {largest} at the top."),
        "hi": ("{who:ka} पैसा **{count}** फंड में है। सबसे बड़ा {largest} है।", "{who:ke} पास **{count}** फंड हैं। सबसे बड़ा {largest} है।", "{who:ke} पोर्टफोलियो में **{count}** फंड हैं। सबसे ऊपर {largest} है।")},
    "portfolio.movers": {
        "en": ("{fund} moved the most, **{change}** since {since}.", "The biggest move since {since} was {fund}, **{change}**.", "Since {since}, {fund} made the biggest difference: **{change}**."),
        "hi": ("{since} से सबसे ज़्यादा बदलाव {fund} में आया, **{change}**।", "{since} के बाद सबसे बड़ा बदलाव {fund} का है, **{change}**।", "{since} से सबसे ज़्यादा फ़र्क {fund} से पड़ा: **{change}**।")},
    "portfolio.money_in_out": {
        "en": ("Since {since}, **{put_in}** went in and **{taken_out}** came out.", "**{put_in}** was invested and **{taken_out}** was taken out since {since}.", "Money in since {since}: **{put_in}**. Money out: **{taken_out}**."),
        "hi": ("{since} से **{put_in}** लगाए गए और **{taken_out}** निकाले गए।", "{since} के बाद **{put_in}** का निवेश हुआ और **{taken_out}** निकले।", "{since} से आया पैसा: **{put_in}**। निकला पैसा: **{taken_out}**।")},
    "portfolio.benchmark_gap.ahead": {"en": ("{who:S} money did better than {benchmark} by **{gap}** a year since {since}.",), "hi": ("{since} से {who:ke} पैसे का रिटर्न {benchmark} से सालाना **{gap}** ज़्यादा रहा।",)},
    "portfolio.benchmark_gap.behind": {"en": ("{who:S} money did less well than {benchmark}, by **{gap}** a year since {since}.",), "hi": ("{since} से {who:ke} पैसे का रिटर्न {benchmark} से सालाना **{gap}** कम रहा।",)},
    "portfolio.not_counted": {"en": ("Not counted, because there is no price: {items}.",), "hi": ("दाम नहीं मिला, इसलिए नहीं गिना गया: {items}।",)},
    "portfolio.early_history": {"en": ("Older transactions of folio {folio} are missing, so its figures may be off.",), "hi": ("फ़ोलियो {folio} के पुराने लेन-देन नहीं मिले, इसलिए इसके आँकड़े थोड़े अलग हो सकते हैं।",)},
    "portfolio.no_prices": {"en": ("There are not two days of prices to compare yet.",), "hi": ("तुलना के लिए अभी दो दिन के दाम नहीं हैं।",)},
    "portfolio.no_return": {"en": ("There is not enough history for a yearly return yet.",), "hi": ("सालाना रिटर्न के लिए अभी पूरा इतिहास नहीं है।",)},
    "portfolio.returns.young": {"en": ("Most of this money has been in for less than a year, so the yearly rate can swing a lot.",), "hi": ("इसमें से ज़्यादातर पैसा एक साल से कम समय से लगा है, इसलिए सालाना दर काफ़ी बदल सकती है।",)},
    "portfolio.returns.one_purchase": {"en": ("One purchase only, so this is the yearly rate of a single investment.",), "hi": ("सिर्फ़ एक बार निवेश हुआ है, इसलिए यह एक ही निवेश की सालाना दर है।",)},
    "portfolio.returns.opening": {"en": ("Part of this money was there before the first statement, so its real buying date is not known.",), "hi": ("इसमें से कुछ पैसा पहले स्टेटमेंट से पहले का है, इसलिए उसकी असली खरीद की तारीख़ पता नहीं है।",)},
    "portfolio.missing": {"en": ("Folio {folio} is counted only up to {date}. A newer statement will fill the gap.",), "hi": ("फ़ोलियो {folio} का हिसाब सिर्फ़ {date} तक का है। नया स्टेटमेंट यह कमी पूरी कर देगा।",)},
    "portfolio.benchmark_gap.period_ahead": {"en": ("{who:S} money did better than {benchmark} by **{gap}** over {period}.",), "hi": ("{period} में {who:ka} पैसा {benchmark} से **{gap}** आगे रहा।",)},
    "portfolio.benchmark_gap.period_behind": {"en": ("{who:S} money did less well than {benchmark}, by **{gap}** over {period}.",), "hi": ("{period} में {who:ka} पैसा {benchmark} से **{gap}** पीछे रहा।",)},
    "portfolio.second_you.behind": {"en": ("Your decisions so far have cost **{difference}**, compared with doing nothing.",), "hi": ("कुछ न बदलने के मुक़ाबले, अब तक के फ़ैसलों की कीमत **{difference}** रही।",)},
    "portfolio.second_you.ahead": {"en": ("Your decisions so far have earned **{difference}** more than doing nothing.",), "hi": ("कुछ न बदलने के मुक़ाबले, अब तक के फ़ैसलों से **{difference}** ज़्यादा बने।",)},
    "portfolio.second_you.flat": {"en": ("Your decisions so far made no difference, compared with doing nothing.",), "hi": ("कुछ न बदलने के मुक़ाबले, अब तक के फ़ैसलों से कोई फ़र्क नहीं पड़ा।",)},
    "portfolio.money_in_out.month": {"en": ("In {period}, **{put_in}** went in and **{taken_out}** came out.",), "hi": ("{period} में **{put_in}** लगाए और **{taken_out}** निकाले।",)},
}
