"""Briefing, goals, 1,000 lives, second you, family, worth a look, suggestions, talk (B3 to B9).
Read common.py first. Nothing here promises a result. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    # Screen k1.
    "briefing.title": {"en": ("While you were away",), "hi": ("जब आप यहाँ नहीं थे",)},
    "briefing.since": {"en": ("Since {since}",), "hi": ("{since} से",)},
    "briefing.touched.down": {
        "en": ("{event} You felt it in one place: **{fund} is down {change}**.", "{event} For you, that meant **{fund} is down {change}**.", "{event} It reached you through {fund}, **down {change}**."),
        "hi": ("{event} आप पर असर एक जगह पड़ा: **{fund} {change} नीचे है**।", "{event} आपके लिए इसका मतलब: **{fund} {change} नीचे**।", "{event} असर {fund} के रास्ते आया, **{change} नीचे**।")},
    "briefing.touched.up": {"en": ("{event} You felt it in one place: **{fund} is up {change}**.",), "hi": ("{event} आप पर असर एक जगह पड़ा: **{fund} {change} ऊपर है**।",)},
    "briefing.more_than_made_up": {"en": ("Your other funds more than made up for it, so {who:s} total is **up {total_change}**.",), "hi": ("आपके बाकी फंड ने इसकी भरपाई से ज़्यादा कर दी, इसलिए {who:ki} कुल रकम **{total_change} ऊपर** है।",)},
    "briefing.total_down": {"en": ("In all, {who:s} total is **down {total_change}**.",), "hi": ("कुल मिलाकर {who:ki} रकम **{total_change} नीचे** है।",)},
    "briefing.own_money": {"en": ("Your money in {sector}",), "hi": ("{sector} में आपका पैसा",)},
    "briefing.not_in_prices": {"en": ("Not in your prices yet",), "hi": ("अभी आपके दामों में नहीं",)},
    "briefing.footer": {"en": ("Prices of {price_date}. News checked at {news_time}.",), "hi": ("{price_date} के दाम। ख़बरें {news_time} पर देखी गईं।",)},
    "briefing.button.what": {"en": ("What should I do?",), "hi": ("मुझे क्या करना चाहिए?",)},
    "briefing.button.how": {"en": ("How do you know?",), "hi": ("यह कैसे पता?",)},
    "briefing.button.talk": {"en": ("Talk about it",), "hi": ("इस पर बात करें",)},
    "briefing.button.not_useful": {"en": ("Not useful",), "hi": ("काम का नहीं",)},
    # Goals (B5).
    "goal.ask.what": {"en": ("What is this money for?",), "hi": ("यह पैसा किस लिए है?",)},
    "goal.ask.how_much": {"en": ("How much would it cost today?",), "hi": ("आज इसका ख़र्च कितना होगा?",)},
    "goal.ask.by_when": {"en": ("By when do you need it?",), "hi": ("यह कब तक चाहिए?",)},
    "goal.ask.fall": {"en": ("If your money fell by a fifth in a year, how would you feel?",), "hi": ("अगर एक साल में आपका पैसा पाँचवाँ हिस्सा घट जाए, तो कैसा लगेगा?",)},
    "goal.ask.emergency": {"en": ("How many months could you live on your savings if income stopped?",), "hi": ("आमदनी रुक जाए तो बचत से कितने महीने चल सकता है?",)},
    "goal.ask.loans": {"en": ("Do you have loans that are not in Unifolio?",), "hi": ("क्या कोई लोन है जो Unifolio में नहीं है?",)},
    "goal.past_year": {"en": ("{year} has already passed. Which year do you mean?",), "hi": ("{year} बीत चुका है। आप किस साल की बात कर रहे हैं?",)},
    "goal.cost_by_then": {"en": ("Cost by then, if prices rise 6% a year: **{cost}**.",), "hi": ("दाम साल में 6% बढ़ें, तो तब का ख़र्च: **{cost}**।",)},
    # 1,000 lives (B6): always a count out of 1,000.
    "lives.save": {"en": ("In **{reached} of 1,000** tries, {goal} was fully paid for by {date}.",), "hi": ("**1,000 में से {reached}** बार {goal} का पूरा ख़र्च {date} तक निकल आया।",)},
    "lives.spend": {"en": ("In **{reached} of 1,000** tries, the money lasted {years} years.",), "hi": ("**1,000 में से {reached}** बार पैसा {years} साल चला।",)},
    "lives.all": {"en": ("In **{reached} of 1,000** tries, all the goals were met.",), "hi": ("**1,000 में से {reached}** बार सारे लक्ष्य पूरे हुए।",)},
    "lives.note": {"en": ("Each try mixes your own past months in a new order. The future can be different from all of them.",), "hi": ("हर बार आपके ही पुराने महीनों को नए क्रम में रखा गया है। आगे का समय इन सबसे अलग हो सकता है।",)},
    "lives.borrowed": {"en": ("{fund} is young, so months before {date} come from its category.",), "hi": ("{fund} नया है, इसलिए {date} से पहले के महीने इसकी कैटेगरी से लिए गए हैं।",)},
    "lives.help.later": {"en": ("What helps most: {goal} one year later. That makes it {reached} of 1,000.",), "hi": ("सबसे ज़्यादा फ़र्क: {goal} एक साल बाद। तब 1,000 में से {reached} बार।",)},
    "lives.help.more": {"en": ("What helps most: ₹5,000 more a month. That makes it {reached} of 1,000.",), "hi": ("सबसे ज़्यादा फ़र्क: महीने में ₹5,000 और। तब 1,000 में से {reached} बार।",)},
    "lives.one.reached": {"en": ("Life {life}: the goal was met, with {left} left over.",), "hi": ("जीवन {life}: लक्ष्य पूरा हुआ, और {left} बचे।",)},
    "lives.one.short": {"en": ("Life {life}: {short} short of the goal.",), "hi": ("जीवन {life}: लक्ष्य से {short} कम।",)},
    "lives.one.ran_out": {"en": ("Life {life}: the money ran out in {year}.",), "hi": ("जीवन {life}: पैसा {year} में ख़त्म हो गया।",)},
    "lives.missing": {"en": ("This needs at least 36 months of history. I have {months}.",), "hi": ("इसके लिए कम से कम 36 महीनों का इतिहास चाहिए। मेरे पास {months} हैं।",)},
    # The you who did nothing (screen x1).
    "second_you.cost": {"en": ("Your decisions so far have cost you",), "hi": ("आपके अब तक के फ़ैसलों की कीमत",)},
    "second_you.gain": {"en": ("Your decisions so far have earned you",), "hi": ("आपके अब तक के फ़ैसलों से फ़ायदा",)},
    "second_you.none": {"en": ("You have made no big changes since you began. There is no other you to compare with.",), "hi": ("शुरू से अब तक आपने कोई बड़ा बदलाव नहीं किया। तुलना के लिए कोई दूसरा रास्ता नहीं है।",)},
    "second_you.others": {"en": ("The other {count} decisions",), "hi": ("बाकी {count} फ़ैसले",)},
    "second_you.fair": {"en": ("Money you did not invest is counted as cash in your hand, so this is a fair comparison.",), "hi": ("जो पैसा आपने नहीं लगाया, उसे नकद गिना गया है, इसलिए तुलना बराबर की है।",)},
    "second_you.gap": {"en": ("The statements have a gap from {since} to {until}, so those months are not counted.",), "hi": ("{since} से {until} तक के स्टेटमेंट नहीं हैं, इसलिए वे महीने नहीं गिने गए।",)},
    # Family (screen x2).
    "clash.title": {"en": ("{who} and {other} are on opposite sides of the same fund.",), "hi": ("{who} और {other} एक ही फंड में उल्टी तरफ़ हैं।",)},
    "clash.meaning": {"en": ("So the family still owns it. It only paid to move it from one person to another.",), "hi": ("यानी फंड अब भी परिवार के पास है। बस एक से दूसरे के पास जाने में ख़र्च हुआ।",)},
    "clash.cost": {"en": ("What the family paid for no change: **{cost}**.",), "hi": ("बिना किसी बदलाव के परिवार का ख़र्च: **{cost}**।",)},
    # Worth a look and suggestions (screens k4, k5, k7). Shown only to testers.
    "look.title": {"en": ("{count} things stand out this month. Biggest first.",), "hi": ("इस महीने {count} बातें ध्यान खींचती हैं। सबसे बड़ी पहले।",)},
    "look.none": {"en": ("Nothing stands out this month.",), "hi": ("इस महीने कुछ ख़ास नहीं है।",)},
    "look.own_limit": {"en": ("{sector} is close to your own limit. You set {limit}, and you are at {share}.",), "hi": ("{sector} आपकी अपनी सीमा के पास है। आपने {limit} तय किया था, अभी {share} है।",)},
    "look.overlap": {"en": ("Two funds do nearly the same job. {fund} and {fund_b} share {share} of their shares.",), "hi": ("दो फंड लगभग एक ही काम करते हैं। {fund} और {fund_b} के {share} शेयर एक जैसे हैं।",)},
    "look.behind": {"en": ("{fund} is behind similar funds: {value} a year against {category_value}.",), "hi": ("{fund} अपने जैसे फंड से पीछे है: सालाना {value}, जबकि उनका {category_value}।",)},
    "suggest.none_fit": {"en": ("No fund fits your limits and dates, so I name none.",), "hi": ("आपकी सीमा और तारीख़ों पर कोई फंड नहीं बैठता, इसलिए मैं कोई नाम नहीं देती।",)},
    "suggest.simple_rules": {"en": ("There is no score for this kind of fund. These are ordered by cost, then size, then smaller swings.",), "hi": ("इस तरह के फंड का स्कोर नहीं है। क्रम ख़र्च, फिर आकार, फिर कम उतार-चढ़ाव से है।",)},
    "suggest.no_cost_data": {"en": ("This month's costs are not loaded yet, so I can't suggest anything today.",), "hi": ("इस महीने के ख़र्च अभी नहीं आए हैं, इसलिए आज कोई सुझाव नहीं दे सकती।",)},
    "suggest.price": {"en": ("Doing this would cost {tax} in tax and {load} in exit load.",), "hi": ("ऐसा करने पर {tax} टैक्स और {load} एग्ज़िट लोड लगेगा।",)},
    # Approved answers when the language model is off or fails its check (screen k3).
    "talk.scale": {"en": ("For scale: {sector} is {share} of {who:s} money, and this move changed {fund} by {change}.",), "hi": ("अंदाज़े के लिए: {who:ke} पैसे का {share} {sector} में है, और इससे {fund} में {change} का फ़र्क आया।",)},
    "talk.worry": {"en": ("That makes sense after a week like this.",), "hi": ("ऐसे हफ़्ते के बाद यह लगना स्वाभाविक है।",)},
    "talk.own_note": {"en": ("You wrote in {date}:",), "hi": ("आपने {date} में लिखा था:",)},
    "talk.disagree": {"en": ("I see it differently. The figure here is **{value}**.",), "hi": ("मेरे हिसाब से ऐसा नहीं है। यहाँ आँकड़ा **{value}** है।",)},
    "talk.fallback": {"en": ("I can't put that into words well enough, so here are the figures.",), "hi": ("इसे ठीक से शब्दों में नहीं कह पा रही, इसलिए आँकड़े ये हैं।",)},
}
