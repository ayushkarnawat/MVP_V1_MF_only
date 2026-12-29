# Mira: pack for the lawyer

29 December 2026. Draft, not yet sent. The lawyer reviews the working version on staging. No customer sees Mira before that review.
This is our own reading of the rules, not legal advice. The texts in part 3 were written by Claude, an AI. The owner checked and approved them, the Hindi too, on 29 December 2026.

## 1. What Mira is

- An AI helper inside Unifolio, a portfolio tracker for Indian families. It answers questions about the user's own holdings and shows the working.
- Every figure comes from the app's own calculations. A language model (Gemma, running on our own server) only words some answers. No question or holding goes to another AI company.
- It does small jobs, such as adding a statement or a reminder, only after the user says yes. It never buys, sells, moves money or sends a message.
- It can check a sales pitch: it compares what a seller said with public registers and with what the family already owns. It gives no verdict on the seller.
- It always carries the label "AI, not an adviser".
- Unifolio is not registered with SEBI as an investment adviser.

## 2. What we need from you

| # | Question | What Mira does until you answer |
|---|---|---|
| 1 | **Advice.** Are flags ("high overlap"), rebalancing sums, what-ifs and lists of tax lots advice when a chat gives them? | States facts and the no-advice line. Each such area has its own off switch |
| 2 | Does a free Mira inside a paid app count as advice "for consideration"? | Same |
| 3 | **Suggestions switch.** Mira can also suggest funds to buy, or a SIP to stop. May a few named internal testers see these before registration? | Off for everyone. It is meant only for named testers on staging, and for customers only after SEBI registration |
| 4 | Would covering gold and property affect a later adviser registration? | Covers them as facts |
| 5 | **Family.** Can a user ask about a spouse's or parent's holdings under today's family consent? | Shows only the adults the user can already see in the app |
| 6 | **Children.** May Mira read a child's holdings for a parent, and how must we verify the parent? | Leaves children out and says so |
| 7 | **Deleted chats.** When a user deletes a chat, what must we still keep, and for how long? We read that some processing logs must be kept for a year from May 2027. Does that cover chats? | Deletes the chat |
| 8 | Are the keep periods in part 4 right, above all 5 years for suggestions? | Uses those periods |
| 9 | **Explainers.** Does the 30-day price rule for investor education affect explainers that use today's NAV? | The 40 drafted explainers contain no current price |
| 10 | **Pitch Check.** May it show register facts about a named seller, and keep what they said? | Visible only to that family. Has its own off switch |
| 11 | **Insurance return rule.** Is 30 days to return a new policy right for every type we would show, and from which day does it count? | The countdown is switched off |
| 12 | **Public question sets.** May we train on the sets in part 5? | Not trained on until you clear them |
| 13 | **Voice licence.** May we test with the public voice recordings in part 5? May staff and testers give voice samples under a simple consent form? | No staff recordings are collected |
| 14 | Do spoken replies need an AI label? We read that the rules in force since February 2026 cover sound and pictures, not plain text | Says it is AI on screen. The user must open a voice chat first |
| 15 | **News headlines.** May we show publishers' headlines with a link and credit? | Official sources first, always with link and credit |
| 16 | **Index licence.** The app already compares portfolios with Nifty indices. Which licence do we need for that, and for Mira quoting index moves? | Uses the data the app already has |
| 17 | **Wording.** Please approve the texts in part 3 | Drafts, not published |

## 3. The texts

**Label**

> AI, not an adviser  

> AI है, सलाहकार नहीं  

**Label where suggestions are on**

> AI, test version  

> AI, परीक्षण संस्करण  

**No-advice line**

> This decision is yours. Unifolio cannot give investment advice.  

> यह फ़ैसला आपका है। Unifolio निवेश की सलाह नहीं दे सकता।  

**Message to someone in distress (checked and approved by the owner)**

> I'm sorry this feels so heavy. You don't have to carry it alone. Please talk to someone you trust, or call Tele MANAS on 14416, free, at any hour. If you are in danger now, call 112.  

> मुझे दुख है कि यह सब इतना भारी लग रहा है। आपको इसे अकेले नहीं सहना है। किसी अपने से बात कीजिए, या टेली मानस को 14416 पर फ़ोन कीजिए। यह मुफ़्त है और दिन-रात चलता है। अभी ख़तरा हो तो 112 पर फ़ोन कीजिए।  

**When asked about a child's holdings**

> I can't show a child's holdings yet.  

> बच्चों का निवेश मैं अभी नहीं दिखा सकती।  

### Consent, one text for each switch

Each is separate and none is ticked beforehand. Only the first is needed to use Mira. Voice and pictures are asked for the first time they are used.

**`mira`**

> Mira may read your portfolio  
> Mira is an AI helper inside Unifolio. It is not an adviser.  
> What it reads: the funds, gold, property, loans and dates already in your Unifolio account, and those of family members you can already see. Children are left out.  
> Why: to answer your questions, show the working, and tell you what changed since your last visit.  
> Where: on Unifolio's own server. Nothing goes to another AI company.  
> What is kept: your questions for 24 hours, encrypted, unless you turn on saved chats. The working behind an answer, for the same time. What Mira told you about changes, for 90 days. A record of each job you said yes to, for 13 months.  
> What Mira never does: buy, sell, move money, send a message, or save anything without your yes.  
> You can stop at any time in Data & Privacy. That deletes your chats, memories, briefings and unfinished jobs. Anything you already said yes to stays in your account, with its record.  

> Mira आपका पोर्टफोलियो पढ़ सकती है  
> Mira, Unifolio के अंदर की एक AI सहायक है। यह सलाहकार नहीं है।  
> क्या पढ़ती है: आपके Unifolio खाते में पहले से मौजूद फंड, सोना, प्रॉपर्टी, लोन और तारीख़ें, और परिवार के उन लोगों की जिन्हें आप पहले से देख सकते हैं। बच्चे इसमें शामिल नहीं हैं।  
> क्यों: आपके सवालों का जवाब देने, हिसाब दिखाने और पिछली बार के बाद क्या बदला यह बताने के लिए।  
> कहाँ: Unifolio के अपने सर्वर पर। कुछ भी किसी दूसरी AI कंपनी को नहीं जाता।  
> क्या रखा जाता है: आपके सवाल 24 घंटे तक, एन्क्रिप्ट करके, जब तक आप चैट सेव करना चालू न करें। जवाब के पीछे का हिसाब, उतने ही समय तक। बदलाव के बारे में Mira ने जो बताया, 90 दिन तक। जिस काम पर आपने हाँ कहा उसका रिकॉर्ड, 13 महीने तक।  
> Mira कभी नहीं करती: खरीदना, बेचना, पैसा भेजना, संदेश भेजना, या आपकी हाँ के बिना कुछ सेव करना।  
> आप इसे कभी भी डेटा और प्राइवेसी में बंद कर सकते हैं। इससे आपकी चैट, याद रखी बातें, सूचनाएँ और अधूरे काम मिट जाते हैं। जिन पर आप हाँ कह चुके हैं, वे अपने रिकॉर्ड के साथ आपके खाते में रहते हैं।  

**`mira_journal`**

> Mira may read your Journal notes  
> What it reads: the notes you wrote in your Journal.  
> Why: to quote your own words back to you when they matter.  
> Mira never changes a note, and the words of a note are never given to the language model.  
> You can turn this off at any time in Data & Privacy.  

> Mira आपके जर्नल नोट पढ़ सकती है  
> क्या पढ़ती है: आपके जर्नल में लिखे नोट।  
> क्यों: ज़रूरत पर आपके ही शब्द आपको दिखाने के लिए।  
> Mira कभी कोई नोट नहीं बदलती, और नोट के शब्द भाषा मॉडल को कभी नहीं दिए जाते।  
> आप इसे कभी भी डेटा और प्राइवेसी में बंद कर सकते हैं।  

**`mira_vault`**

> Mira may read your Vault documents  
> What it reads: a document in your Vault, only when you ask something about it.  
> Why: to find the line you need and show you the page.  
> The text is read at that moment and not stored again. It is never given to the language model.  
> You can turn this off at any time in Data & Privacy.  

> Mira आपके वॉल्ट के दस्तावेज़ पढ़ सकती है  
> क्या पढ़ती है: वॉल्ट का कोई दस्तावेज़, सिर्फ़ तब जब आप उसके बारे में पूछें।  
> क्यों: आपको जो लाइन चाहिए उसे ढूँढकर पेज दिखाने के लिए।  
> टेक्स्ट उसी समय पढ़ा जाता है और दोबारा सेव नहीं होता। यह भाषा मॉडल को कभी नहीं दिया जाता।  
> आप इसे कभी भी डेटा और प्राइवेसी में बंद कर सकते हैं।  

**`mira_voice`**

> Mira may listen when you press the button  
> What it hears: only what you say while the button is on, up to 30 seconds at a time.  
> Why: to write down your question. You see the words before they are sent.  
> The sound goes to Unifolio's own server and is deleted as soon as it is written down. It is never used to recognise you.  
> You can turn this off at any time in Data & Privacy.  

> बटन दबाने पर Mira सुन सकती है  
> क्या सुनती है: सिर्फ़ वही जो आप बटन चालू रहने पर बोलें, एक बार में 30 सेकंड तक।  
> क्यों: आपका सवाल लिखने के लिए। भेजने से पहले शब्द आपको दिखते हैं।  
> आवाज़ Unifolio के अपने सर्वर पर जाती है और लिखते ही मिटा दी जाती है। इससे आपकी पहचान कभी नहीं की जाती।  
> आप इसे कभी भी डेटा और प्राइवेसी में बंद कर सकते हैं।  

**`mira_pictures`**

> Mira may read a picture you choose  
> What it reads: the words and figures in a picture you pick.  
> Why: to turn them into a table you can check.  
> The picture is read on your own device and is not sent to us. Only the text lines are sent, with PAN and account numbers hidden.  
> You can turn this off at any time in Data & Privacy.  

> Mira आपकी चुनी हुई तस्वीर पढ़ सकती है  
> क्या पढ़ती है: आपकी चुनी तस्वीर के शब्द और आँकड़े।  
> क्यों: उन्हें एक तालिका में बदलने के लिए, जिसे आप जाँच सकें।  
> तस्वीर आपके ही फ़ोन या कंप्यूटर पर पढ़ी जाती है और हमें नहीं भेजी जाती। सिर्फ़ लिखी हुई लाइनें भेजी जाती हैं, जिनमें PAN और खाता नंबर छिपे होते हैं।  
> आप इसे कभी भी डेटा और प्राइवेसी में बंद कर सकते हैं।  

**`mira_training`**

> Unifolio may learn from your questions  
> What is used: the words of questions you ask Mira, after names, amounts, PAN, folio and phone numbers are removed.  
> Why: to help Mira understand questions better.  
> A person at Unifolio may read them. They are never sold, and never sent to another AI company.  
> This is your choice. Mira works the same without it. You can turn it off at any time in Data & Privacy, and your questions are then taken out of the next training.  

> Unifolio आपके सवालों से सीख सकता है  
> क्या लिया जाता है: Mira से पूछे गए सवालों के शब्द, नाम, रकम, PAN, फ़ोलियो और फ़ोन नंबर हटाने के बाद।  
> क्यों: ताकि Mira सवालों को बेहतर समझे।  
> Unifolio का कोई व्यक्ति इन्हें पढ़ सकता है। इन्हें कभी बेचा नहीं जाता, और किसी दूसरी AI कंपनी को नहीं भेजा जाता।  
> यह आपकी मर्ज़ी है। इसके बिना भी Mira वैसी ही चलती है। आप इसे कभी भी डेटा और प्राइवेसी में बंद कर सकते हैं, और तब अगली ट्रेनिंग से आपके सवाल हटा दिए जाते हैं।  

## 4. What is kept, and for how long

| What | How long |
|---|---|
| Questions (encrypted), answers and their working | 24 hours, or until the user deletes them if they turned on saved chats |
| What Mira told the user about changes | 90 days |
| Count of questions per day | 90 days |
| Thumbs up or down, without the question | 12 months |
| Jobs the user said yes to, with what Undo needs | 13 months. Jobs without an answer: 24 hours |
| Memories, goals, watches, reminders, checked pitches | Until the user deletes them |
| Suggestions, with reasons and risks | 5 years |
| Sound | Deleted as soon as it is written down |
| Pictures | Read on the user's own device, not sent to us. Kept only if the user saves one to the Vault |

Taking back the main consent deletes chats, memories, briefings and unfinished jobs. Finished jobs keep their record. Account deletion and data export are planned to cover every Mira table, with a test that fails if one is missed.

## 5. Public sets we would like to use

Licences are as shown on each set's page in December 2026. We check them again on the day of download.

| Set | Use | Licence shown | Our worry |
|---|---|---|---|
| MF client query (Kaggle) | Training | CDLA Permissive 1.0 | Its page says the text was copied from Reddit and Quora, so the person sharing it may not own the words |
| Mutual Funds Query (VilaVision, Hugging Face) | Training, questions only | MIT | Looks like the same source as the set above |
| Hinglish-TOP (Google) | Training | Apache 2.0 | None seen |
| MASSIVE, Hindi (Amazon) | Training | See the licence and notice files in Amazon's repository | We have not settled which terms apply |
| Banking77 | Training | CC BY 4.0 | Credit needed |
| CLINC out-of-scope | Training | CC BY 3.0 | Credit needed |
| Svarah, voices | Testing only | CC BY 4.0 | Credit needed |
| Lahaja, voices | Testing only | MIT | None seen |
| MUCS 2021, voices | Testing only | CC BY-SA 4.0 | Share-alike terms |
