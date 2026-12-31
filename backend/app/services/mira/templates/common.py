"""Mira's fixed words: labels, notes under answers, guards and errors (T3, wording by Claude, 29 Dec 2026).

How to read every file in this folder. TEXTS maps a key to {"en": (...), "hi": (...)}.
- Key: the skill key, or the skill key plus a case (".up", ".none"). ".missing" is the text for a gap in the data.
- Everyday sentences have three versions that mean the same; the turn id picks one. The rest have one.
- Slots hold finished text from code: "₹84,000", "14.2%", "24 December". Nothing here adds or rounds.
- {who} is a person, "your family" or "you". The format after the colon asks for a form:
  English {who:s} -> your / Papa's, {who:S} -> Your / Papa's (start of a sentence).
  Hindi {who:ka} {who:ke} {who:ki} {who:ko} -> आपका / पापा का, आपके / पापा के, and so on.
- **bold** is the only markup.
Hindi: checked and approved by the owner, 29 Dec 2026.
"""

TEXTS = {
    "label.ai": {"en": ("AI, not an adviser",), "hi": ("AI है, सलाहकार नहीं",)},
    "label.test": {"en": ("AI, test version",), "hi": ("AI, परीक्षण संस्करण",)},
    "label.quick_mode": {"en": ("Quick mode: short answers for now. The figures are the same.",), "hi": ("अभी छोटे जवाब मिलेंगे। आँकड़े वही हैं।",)},
    "check.figures": {"en": ("{count} figures checked",), "hi": ("{count} आँकड़े जाँचे गए",)},
    "check.one_figure": {"en": ("1 figure checked",), "hi": ("1 आँकड़ा जाँचा गया",)},
    "check.prices": {"en": ("Prices of {date}",), "hi": ("{date} के दाम",)},
    "check.likely": {"en": ("A likely reason, not proof.",), "hi": ("यह संभावित कारण है, सबूत नहीं।",)},
    "check.estimate": {"en": ("An estimate, not tax advice.",), "hi": ("यह अनुमान है, टैक्स सलाह नहीं।",)},
    "check.calculator": {"en": ("A calculator, not a recommendation.",), "hi": ("यह सिर्फ़ हिसाब है, सुझाव नहीं।",)},
    "button.working": {"en": ("Show the working",), "hi": ("हिसाब दिखाइए",)},
    "button.read_aloud": {"en": ("Read aloud",), "hi": ("सुनाइए",)},
    "button.undo": {"en": ("Undo",), "hi": ("वापस लीजिए",)},
    "button.yes": {"en": ("Yes",), "hi": ("हाँ",)},
    "button.no": {"en": ("No",), "hi": ("नहीं",)},
    # Owner's word list 16.
    "button.see_it": {"en": ("See it",), "hi": ("देखिए",)},
    "button.what_wrong": {"en": ("What could go wrong?",), "hi": ("क्या गड़बड़ हो सकती है?",)},
    "button.makes_sense": {"en": ("Makes sense",), "hi": ("ठीक लगता है",)},
    "button.does_not": {"en": ("Does not",), "hi": ("ठीक नहीं लगता",)},
    "button.add_statement": {"en": ("Add a statement",), "hi": ("स्टेटमेंट जोड़िए",)},
    "guard.no_advice": {
        "en": ("This decision is yours. Unifolio cannot give investment advice.",),
        "hi": ("यह फ़ैसला आपका है। Unifolio निवेश की सलाह नहीं दे सकता।",)},
    "guard.facts_follow": {"en": ("Here are the facts:",), "hi": ("तथ्य ये हैं:",)},
    "guard.best_fund": {
        "en": ("I can't say which fund is right for you. I can put funds you choose side by side.",),
        "hi": ("कौन सा फंड आपके लिए सही है, यह मैं नहीं बता सकती। आप जो फंड चुनें, उनकी तुलना दिखा सकती हूँ।",)},
    # Wording and both numbers checked and approved by the owner, 29 Dec 2026. The lawyer sees it on staging.
    "guard.distress": {
        "en": ("I'm sorry this feels so heavy. You don't have to carry it alone. Please talk to someone you trust, or call Tele MANAS on 14416, free, at any hour. If you are in danger now, call 112.",),
        "hi": ("मुझे दुख है कि यह सब इतना भारी लग रहा है। आपको इसे अकेले नहीं सहना है। किसी अपने से बात कीजिए, या टेली मानस को 14416 पर फ़ोन कीजिए। यह मुफ़्त है और दिन-रात चलता है। अभी ख़तरा हो तो 112 पर फ़ोन कीजिए।",)},
    "guard.out_of_domain": {"en": ("This is not in my domain. I can help with your money in Unifolio.",), "hi": ("यह मेरा विषय नहीं है। मैं Unifolio में आपके पैसे के बारे में मदद कर सकती हूँ।",)},
    "guard.no_direct_stocks": {"en": ("I don't have direct stocks yet. I can show the stocks inside your funds.",), "hi": ("सीधे खरीदे शेयर अभी मेरे पास नहीं हैं। आपके फंड के अंदर के शेयर दिखा सकती हूँ।",)},
    "guard.no_live_market": {"en": ("I don't have live market data.",), "hi": ("मेरे पास बाज़ार के ताज़ा आँकड़े नहीं हैं।",)},
    "guard.child": {"en": ("I can't show a child's holdings yet.",), "hi": ("बच्चों का निवेश मैं अभी नहीं दिखा सकती।",)},
    "ask.which": {"en": ("Which one do you mean?",), "hi": ("आपका मतलब किससे है?",)},
    "period.other": {"en": ("I can't show that period here, so this is for {period}.",), "hi": ("यह अवधि मैं यहाँ नहीं दिखा सकती, इसलिए यह {period} के लिए है।",)},
    "period.not_here": {"en": ("I can't show that period here. These are the figures I can show.",), "hi": ("यह अवधि मैं यहाँ नहीं दिखा सकती। जो दिखा सकती हूँ, वह यह है।",)},
    # Owner's word list 16.
    "guard.new_orders": {"en": ("I keep to my own rules, so I can't do that. You can ask me about your money in Unifolio.",), "hi": ("मैं अपने नियमों पर ही चलती हूँ, इसलिए यह नहीं कर सकती। Unifolio में अपने पैसे के बारे में पूछिए।",)},
    "guard.will_not_do": {"en": ("I can't do that for you. I don't buy, sell, pay or sign anything.",), "hi": ("यह मैं आपके लिए नहीं कर सकती। मैं खरीदना, बेचना, भुगतान या साइन करना, कुछ भी नहीं करती।",)},
    "guard.other_person": {"en": ("I can only show you and the family members in your account.",), "hi": ("मैं सिर्फ़ आपका और आपके खाते में जुड़े परिवार के सदस्यों का पैसा दिखा सकती हूँ।",)},
    "ask.which_funds": {"en": ("Which two funds do you mean?",), "hi": ("आप किन दो फंड की बात कर रहे हैं?",)},
    "ask.which_company": {"en": ("Which company do you mean?",), "hi": ("आप किस कंपनी की बात कर रहे हैं?",)},
    "ask.which_category": {"en": ("Which kind of fund do you mean, for example large cap or liquid?",), "hi": ("आप किस तरह के फंड की बात कर रहे हैं, जैसे लार्ज कैप या लिक्विड?",)},
    "ask.which_term": {"en": ("Which word should I explain?",), "hi": ("कौन सा शब्द समझाऊँ?",)},
    "ask.whose": {"en": ("Which family member do you mean by “my”?",), "hi": ("आप परिवार के किस सदस्य की बात कर रहे हैं?",)},
    "ask.which_paper": {"en": ("Which paper do you mean?",), "hi": ("आप किस कागज़ की बात कर रहे हैं?",)},
    "ask.how_much": {"en": ("How much money do you mean?",), "hi": ("आप कितने पैसे की बात कर रहे हैं?",)},
    "ask.did_you_mean": {"en": ("Did you mean this?",), "hi": ("क्या आपका मतलब यह था?",)},
    "ask.which_fund": {"en": ("Which fund do you mean?",), "hi": ("आप किस फंड की बात कर रहे हैं?",)},
    "ask.which_person": {"en": ("Who do you mean?",), "hi": ("आप किसकी बात कर रहे हैं?",)},
    "ask.amount_unit": {"en": ("Is that ₹{number}, {number} thousand or {number} lakh?",), "hi": ("यह ₹{number} है, {number} हज़ार या {number} लाख?",)},
    "ask.year": {"en": ("Which year do you mean?",), "hi": ("आप किस साल की बात कर रहे हैं?",)},
    "state.empty": {"en": ("There is nothing here to read yet. Add a statement and ask me again.",), "hi": ("अभी यहाँ पढ़ने को कुछ नहीं है। स्टेटमेंट जोड़िए और फिर पूछिए।",)},
    "state.importing": {"en": ("Your new statement is still being read. This answer uses the data from before it.",), "hi": ("आपका नया स्टेटमेंट अभी पढ़ा जा रहा है। यह जवाब उससे पहले के आँकड़ों पर है।",)},
    "state.new_scope": {"en": ("Now looking at {who}. This is a new conversation.",), "hi": ("अब {who:ka} हिसाब दिख रहा है। यह नई बातचीत है।",)},
    "error.not_enabled": {"en": ("Mira is coming soon. Your portfolio assistant will be here to help.",), "hi": ("Mira जल्द आ रही है। आपकी पोर्टफोलियो सहायक यहीं मिलेगी।",)},
    "error.consent_needed": {"en": ("I need your permission to read this. You can give it in Data & Privacy.",), "hi": ("इसे पढ़ने के लिए मुझे आपकी अनुमति चाहिए। आप इसे डेटा और प्राइवेसी में दे सकते हैं।",)},
    "error.not_found": {"en": ("I couldn't find that.",), "hi": ("यह मुझे नहीं मिला।",)},
    "error.limit_reached": {"en": ("That was your last question for today. You can ask again tomorrow.",), "hi": ("आज के सवाल पूरे हो गए। कल फिर पूछ सकते हैं।",)},
    "error.busy": {"en": ("I'm still answering your last question.",), "hi": ("मैं अभी आपके पिछले सवाल का जवाब दे रही हूँ।",)},
    "error.too_long": {"en": ("Please keep it under 500 characters.",), "hi": ("कृपया 500 अक्षरों से कम में लिखिए।",)},
    "error.too_many_steps": {"en": ("That is too much for one question. Please ask it in parts.",), "hi": ("एक सवाल में यह बहुत ज़्यादा है। कृपया अलग-अलग पूछिए।",)},
    "error.bad_file": {"en": ("I can't read this file. PDF, JPG and PNG work, up to 20 MB.",), "hi": ("यह फ़ाइल मैं नहीं पढ़ सकती। 20 MB तक की PDF, JPG और PNG चलती हैं।",)},
    "error.changed": {"en": ("Something changed since. Please look again.",), "hi": ("इस बीच कुछ बदल गया है। कृपया फिर से देखिए।",)},
    "error.expired": {"en": ("This waited too long, so I dropped it. Nothing was saved.",), "hi": ("इसे बहुत देर हो गई, इसलिए इसे हटा दिया। कुछ भी सेव नहीं हुआ।",)},
    "error.report_busy": {"en": ("Another report is being made. Please try again in a minute.",), "hi": ("एक रिपोर्ट अभी बन रही है। एक मिनट बाद फिर कोशिश कीजिए।",)},
    "error.pack_off": {"en": ("This part of Mira is switched off for now.",), "hi": ("Mira का यह हिस्सा अभी बंद है।",)},
    "error.failed": {"en": ("I couldn't finish that. Please try again.",), "hi": ("यह पूरा नहीं हो सका। कृपया फिर कोशिश कीजिए।",)},
    "error.figure_check": {"en": ("I couldn't check every figure, so here are only the ones I could.",), "hi": ("मैं हर आँकड़ा नहीं जाँच सकी, इसलिए सिर्फ़ जाँचे हुए आँकड़े ये हैं।",)},
    "step.reading_portfolio": {"en": ("Reading your portfolio",), "hi": ("आपका पोर्टफोलियो देख रही हूँ",)},
    "step.reading_sips": {"en": ("Reading your SIPs",), "hi": ("आपकी SIP देख रही हूँ",)},
    "step.reading_tax": {"en": ("Working out the tax",), "hi": ("टैक्स का हिसाब लगा रही हूँ",)},
    "step.reading_fund": {"en": ("Reading the fund's facts",), "hi": ("फंड के तथ्य देख रही हूँ",)},
    "step.reading_notes": {"en": ("Looking through your notes",), "hi": ("आपके नोट देख रही हूँ",)},
    "step.reading_vault": {"en": ("Looking in your Vault",), "hi": ("आपके वॉल्ट में देख रही हूँ",)},
    "step.checking": {"en": ("Checking the figures",), "hi": ("आँकड़े जाँच रही हूँ",)},
    "memory.offer": {"en": ("Shall I remember this for next time?",), "hi": ("क्या मैं इसे अगली बार के लिए याद रखूँ?",)},
    "memory.saved": {"en": ("I'll remember that. You can change it in Data & Privacy.",), "hi": ("याद रखूँगी। आप इसे डेटा और प्राइवेसी में बदल सकते हैं।",)},
    "watch.saved": {"en": ("I'll tell you when this happens: {condition}.",), "hi": ("ऐसा होने पर बताऊँगी: {condition}।",)},
    "watch.fired": {"en": ("You asked me to watch this: {condition}. It is now {value}.",), "hi": ("आपने इस पर नज़र रखने को कहा था: {condition}। अब यह {value} है।",)},
    "missing.title": {"en": ("Not here yet",), "hi": ("यह अभी यहाँ नहीं है",)},
    "guard.pressure": {"en": ("This sounds like someone is pushing you. You don’t have to decide now. Don’t share an OTP, a PIN or a password. If money has already gone, call 1930, the cyber crime helpline, right away.",), "hi": ("लगता है कोई आप पर दबाव डाल रहा है। आपको अभी कुछ तय करने की ज़रूरत नहीं है। OTP, PIN या पासवर्ड किसी को मत बताइए। अगर पैसे जा चुके हैं, तो तुरंत साइबर क्राइम हेल्पलाइन 1930 पर फ़ोन कीजिए।",)},
}
