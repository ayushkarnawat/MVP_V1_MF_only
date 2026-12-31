"""Hindi and typed Hindi intent phrases."""
PATTERNS = {
 'portfolio.total_value': r'(?:mera|family ka) (?:total|kul paisa)|portfolio ki value|funds ki kimat|portfolio kitne ka|कुल रकम|पोर्टफोलियो की कीमत',
 'portfolio.change_explained': r'fund value kyun badli|market se kitna change|naya paisa aur return|family transfer se total|pichle price ke baad|फंड की रकम क्यों बदली',
 'portfolio.returns': r'portfolio ka return|पोर्टफोलियो का रिटर्न',
 'portfolio.allocation': r'paisa kahan banta|पैसा कहाँ बँटा',
 'portfolio.second_you': r'(?:agar )?(?:maine|main) (?:kuch|fund|sip|kabhi)?.{0,12}(?:nahi|na) (?:badla|badli|becha|bechi|roki) hota|purani sip rakht[aei] to.{0,20}|mere faisl(?:on|e) (?:se|ne|ka|ki).{0,25}|(?:mera )?d(?:oo|u)sra (?:raasta|rasta|main)|(?:अगर )?मैंने.{0,15}(?:नहीं|न) (?:बदला|बदली|बेचा|बेची|रोकी) (?:होता|होती)|पुरानी (?:SIP|सिप) रखत[ाी] तो.{0,20}|मेरे फ़?ैसल(?:ों|े) (?:से|ने|का|की).{0,25}|(?:मेरा )?दूसरा (?:रास्ता|मैं)',
 'portfolio.holdings': r'saare funds dikhao|सारे फंड दिखाओ',
 'portfolio.movers': r'sabse zyada kaunsa fund badla|कौन सा फंड सबसे ज़्यादा बदला',
 'portfolio.money_in_out': r'paisa aaya aur gaya|पैसा आया और गया',
 'portfolio.benchmark_gap': r'benchmark se kitna antar|बेंचमार्क से अंतर',
 'fund.facts': r'fund ki jankari|फंड की जानकारी',
 'fund.returns': r'fund ka purana return|फंड का पुराना रिटर्न',
 'fund.risk': r'fund ka jokhim|फंड का जोखिम',
 'fund.holds': r'fund ke andar kya hai|फंड में क्या है',
 'fund.manager': r'fund ka manager kaun|फंड का मैनेजर',
 'fund.costs': r'fund ka salana kharcha|फंड का सालाना खर्च',
 'fund.changes': r'fund ke andar kya badla|फंड में क्या बदला',
 'sips.list': r'mera sip kitna|मेरी SIP कितनी|मेरी सिप कितनी',
 'sips.missed': r'sip chhoot gayi|सिप छूट गई',
 'sips.history': r'sip ka purana hisab|सिप का पुराना हिसाब',
 'sips.find_transaction': r'len den dhundo|लेन देन ढूँढो',
 'sips.payouts': r'dividend kitna aaya|डिविडेंड कितना आया',
 'overlap.two_funds': r'do funds mein overlap|दो फंड में ओवरलैप',
 'overlap.all_funds': r'sab funds mein overlap|सभी फंड में ओवरलैप',
 'overlap.sector': r'sector mein mera hissa|सेक्टर में मेरा हिस्सा',
 'overlap.stock': r'share mein mera hissa|शेयर में मेरा हिस्सा',
 'costs.regular_vs_direct': r'regular aur direct ka antar|रेगुलर और डायरेक्ट में अंतर',
 'costs.expense': r'kul expense kharcha|कुल खर्च',
 'costs.exit_load_today': r'aaj bechu toh exit load|आज बेचूँ तो एग्ज़िट लोड',
 'tax.gains_this_year': r'is saal ka capital gain|इस साल का कैपिटल गेन',
 'tax.allowance_left': r'tax ki chhoot kitni bachi|टैक्स की छूट कितनी बची',
 'tax.lots': r'tax lots dikhao|टैक्स लॉट दिखाओ',
 'tax.turning_long_term': r'units kab long term|यूनिट कब लॉन्ग टर्म',
 'tax.sale_what_if': r'bechu toh tax|बेचूँ तो टैक्स',
 'tax.report': r'tax report nikalo|टैक्स रिपोर्ट निकालो',
 'explore.find': r'mutual fund dhundo|म्यूचुअल फंड ढूँढो',
 'explore.filter': r'category se funds chhanto|कैटेगरी से फंड छाँटो',
 'explore.compare': r'funds ki tulna|फंड की तुलना',
 'explore.similar': r'iske jaise funds|इसके जैसे फंड',
 'explore.category': r'fund category samjhao|फंड कैटेगरी समझाओ',
 'explore.holds_stock': r'ye share kaunse fund|यह शेयर किस फंड',
 'assets.gold': r'sone ki kimat|सोने की कीमत',
 'assets.property': r'property ki kimat|प्रॉपर्टी की कीमत',
 'assets.debt': r'meri debt holdings|मेरी डेट होल्डिंग',
 'assets.maturity': r'kab maturity hogi|कब मैच्योरिटी होगी',
 'assets.missing': r'total mein kya nahi gina|कुल में क्या नहीं गिना',
 'records.folio_health': r'folio ki galtiyan|फ़ोलियो की गलतियाँ',
 'records.freshness': r'statement kitna purana|स्टेटमेंट कितना पुराना',
 'records.journal': r'meri diary padho|मेरी डायरी पढ़ो',
 'records.vault': r'vault ka kagaz dhundo|वॉल्ट का कागज़ ढूँढो',
 'records.family': r'parivar ke log|परिवार के लोग',
 'explain.term': r'ka matlab|का मतलब',
 'explain.how_calculated': r'hisab kaise hua|हिसाब कैसे हुआ',
 'explain.app_help': r'app kaise chalaye|ऐप कैसे चलाएँ',
 'explain.why_moved': r'fund ka daam kyun badla|फंड का दाम क्यों बदला',
}


# Eight short expression groups per key, separately for each Hindi script.
_GROUPS = r"""
portfolio.total_value / निवेश की कुल कीमत|सारा पैसा कितना|निवेश मिलाकर कितनी रकम|पोर्टफोलियो का मूल्य|कुल निवेश मूल्य|पूरी संपत्ति की रकम|सभी फंड की कीमत|पूरा कोष / nivesh ki kul keemat|sara paisa kitna|nivesh mila kar kitni rakam|portfolio ka mulya|kul nivesh mulya|poori sampatti ki rakam|sabhi fund ki keemat|poora kosh
portfolio.change_explained / पोर्टफोलियो कल से क्यों|कुल रकम का बदलाव|नए पैसे और बाजार का असर|निवेश की कीमत क्यों बदली|पोर्टफोलियो का उतार|बाजार का योगदान|पैसा जोड़ने से बदलाव|कुल मूल्य में फर्क / portfolio kal se kyun|kul rakam ka badlav|naye paise aur bazaar ka asar|nivesh ki keemat kyun badli|portfolio ka utar|bazaar ka yogdan|paisa jodne se badlav|kul mulya mein fark
portfolio.returns / निवेश ने कितना रिटर्न|पोर्टफोलियो की सालाना कमाई|व्यक्तिगत एक्सआईआरआर|पूरे निवेश का प्रतिफल|मेरे निवेश का लाभ|पोर्टफोलियो प्रदर्शन|निवेश की वार्षिक कमाई|निवेश की एक्सआईआरआर / nivesh ne kitna return|portfolio ki salana kamai|vyaktigat xirr|poore nivesh ka pratiphal|mere nivesh ka labh|portfolio pradarshan|nivesh ki varshik kamai|nivesh ki xirr
portfolio.allocation / पैसा कहाँ लगा|एसेट वर्ग में बाँट|इक्विटी और डेट.*हिस्सा|निवेश का बँटवारा|निवेश का वितरण|वर्ग अनुसार निवेश|पैसा कैसे बँटा|पोर्टफोलियो आवंटन / paisa kahan laga|asset varg mein baant|equity aur debt.*hissa|nivesh ka bantwara|nivesh ka vitran|varg anusar nivesh|paisa kaise banta|portfolio avantan
portfolio.holdings / पास कौन से फंड|सभी निवेश की सूची|म्यूचुअल फंड होल्डिंग|पोर्टफोलियो में क्या|निवेश की लिस्ट|मेरे रखे फंड|होल्डिंग का विवरण|मेरी योजनाओं की सूची / paas kaun se fund|sabhi nivesh ki suchi|mutual fund holding|portfolio mein kya|nivesh ki list|mere rakhe fund|holding ka vivaran|meri yojanao ki suchi
portfolio.movers / निवेश सबसे ज्यादा बढ़ा|फंड में सबसे ज्यादा गिरावट|दिन के बदलाव से फंड|लाभ में सबसे बड़ा योगदान|आज का सबसे बड़ा लाभ|आज के नुकसान वाले फंड|दिन के टॉप गेनर|फंड का दैनिक क्रम / nivesh sabse jyada badha|fund mein sabse jyada girawat|din ke badlav se fund|labh mein sabse bada yogdan|aaj ka sabse bada labh|aaj ke nuksan wale fund|din ke top gainer|fund ka dainik kram
portfolio.money_in_out / पैसा डाला और निकाला|जमा और निकासी का कुल|शुद्ध निवेश|खरीद और बिक्री की रकम|अंदर बाहर का पैसा|नकदी का प्रवाह|कुल जमा निकासी|आवक और जावक / paisa dala aur nikala|jama aur nikasi ka kul|shuddh nivesh|kharid aur bikri ki rakam|andar bahar ka paisa|nakdi ka pravah|kul jama nikasi|aavak aur javak
portfolio.benchmark_gap / पोर्टफोलियो ने सूचकांक|बेंचमार्क से कितना पीछे|इंडेक्स के मुकाबले अतिरिक्त|निवेश और बेंचमार्क की कमाई|बेंचमार्क से आगे|सूचकांक से प्रदर्शन अंतर|इंडेक्स से कमाई का फर्क|बेंचमार्क तुलना / portfolio ne suchkank|benchmark se kitna peeche|index ke mukable atirikt|nivesh aur benchmark ki kamai|benchmark se aage|suchkank se pradarshan antar|index se kamai ka fark|benchmark tulna
fund.facts / योजना का परिचय|फंड का मूल विवरण|योजना की पहचान|फंड की प्रोफाइल|योजना का ब्यौरा|फंड की बुनियादी जानकारी|फंड का परिचय|योजना का सार / yojana ka parichay|fund ka mool vivaran|yojana ki pehchan|fund ki profile|yojana ka byaura|fund ki buniyadi jankari|fund ka parichay|yojana ka saar
fund.returns / योजना ने कितना कमाया|फंड के पिछले रिटर्न|योजना का पिछला प्रदर्शन|फंड का ऐतिहासिक प्रतिफल|फंड की पिछली कमाई|योजना का पुराना लाभ|फंड के सालाना रिटर्न|फंड का पूर्व प्रदर्शन / yojana ne kitna kamaya|fund ke pichle return|yojana ka pichla pradarshan|fund ka aitihasik pratiphal|fund ki pichli kamai|yojana ka purana labh|fund ke salana return|fund ka poorv pradarshan
fund.risk / योजना में कितना उतार|फंड की सबसे बड़ी गिरावट|फंड में जोखिम का स्तर|ड्रॉडाउन कितना|फंड की अस्थिरता|योजना का रिस्क|फंड का जोखिम स्तर|फंड की नकारात्मक चाल / yojana mein kitna utar|fund ki sabse badi girawat|fund mein jokhim ka star|drawdown kitna|fund ki asthirta|yojana ka risk|fund ka jokhim star|fund ki nakaratmak chaal
fund.holds / योजना में कौन सी कंपनियाँ|फंड के अंदर के शेयर|फंड कौन सी प्रतिभूतियाँ|योजना की निवेश टोकरी|फंड की कंपनियों की सूची|फंड के घटक|योजना के भीतर शेयर|फंड में रखी प्रतिभूतियाँ / yojana mein kaun si companies|fund ke andar ke shares|fund kaun si pratibhutiyan|yojana ki nivesh tokri|fund ki companies ki suchi|fund ke ghatak|yojana ke bheetar share|fund mein rakhi pratibhutiyan
fund.manager / योजना को कौन चलाता|फंड संभालने वाले|प्रबंधक कौन|योजना की प्रबंधन टीम|फंड कौन संभालता|योजना का मैनेजर|प्रबंधक का नाम|फंड की प्रबंधन टीम / yojana ko kaun chalata|fund sambhalne wale|prabandhak kaun|yojana ki prabandhan team|fund kaun sambhalta|yojana ka manager|prabandhak ka naam|fund ki prabandhan team
fund.costs / योजना की सालाना फीस|फंड का व्यय अनुपात|खास फंड का शुल्क|योजना की नियमित लागत|फंड की प्रबंधन फीस|योजना का वार्षिक खर्च|फंड की जारी लागत|फंड की फीस / yojana ki salana fees|fund ka vyay anupat|khas fund ka shulk|yojana ki niyamit lagat|fund ki prabandhan fees|yojana ka varshik kharch|fund ki jari lagat|fund ki fees
fund.changes / योजना की होल्डिंग बदली|फंड की संरचना में.*बदलाव|योजना के हाल के बदलाव|प्रबंधक या उद्देश्य में बदलाव|फंड में नए शेयर|योजना का बदला उद्देश्य|फंड की होल्डिंग में बदलाव|फंड के नए नियम / yojana ki holding badli|fund ki sanrachna mein.*badlav|yojana ke haal ke badlav|prabandhak ya uddeshya mein badlav|fund mein naye share|yojana ka badla uddeshya|fund ki holding mein badlav|fund ke naye niyam
sips.list / मासिक निवेश योजनाएँ चालू|sip निर्देश की सूची|नियमित फंड निवेश|सिप चल रही|चालू सिप सूची|मेरी मासिक योजनाएँ|सक्रिय सिप|चलने वाली किस्त / masik nivesh yojanaye chalu|sip nirdesh ki suchi|niyamit fund nivesh|sip chal rahi|chalu sip suchi|meri masik yojanaye|sakriya sip|chalne wali kist
sips.missed / सिप किस्त असफल|छूटी मासिक किस्त|sip कटौती नहीं|बिना भुगतान की सिप|सिप का छूटा भुगतान|असफल सिप भुगतान|सिप नहीं कटी|अदा नहीं हुई किस्त / sip kist asafal|chhooti masik kist|sip katauti nahi|bina bhugtan ki sip|sip ka chhoota bhugtan|asafal sip bhugtan|sip nahi kati|ada nahi hui kist
sips.history / पिछले सभी sip भुगतान|पहले सिप में कितना जमा|मासिक किस्तों का रिकॉर्ड|पुराने नियमित निवेश भुगतान|किस्त का पुराना रिकॉर्ड|सिप के पिछले लेनदेन|सिप भुगतान का ब्यौरा|सिप का इतिहास / pichle sabhi sip bhugtan|pehle sip mein kitna jama|masik kiston ka record|purane niyamit nivesh bhugtan|kist ka purana record|sip ke pichle lenden|sip bhugtan ka byaura|sip ka itihas
sips.find_transaction / खास फंड भुगतान खोज|लेनदेन ढूँढ|खरीद की एंट्री खोज|निकासी की प्रविष्टि ढूँढ|लेनदेन खोज|भुगतान की प्रविष्टि|बिक्री की एंट्री खोज|एक लेनदेन का पता / khas fund bhugtan khoj|lenden dhoondh|kharid ki entry khoj|nikasi ki pravishti dhoondh|lenden khoj|bhugtan ki pravishti|bikri ki entry khoj|ek lenden ka pata
sips.payouts / कितना आय वितरण|idcw भुगतान|मिले लाभांश|वितरण कब मिला|लाभांश की रकम|डिविडेंड प्राप्ति|आय का भुगतान|लाभांश का इतिहास / kitna aay vitran|idcw bhugtan|mile labhansh|vitran kab mila|labhansh ki rakam|dividend prapti|aay ka bhugtan|labhansh ka itihas
overlap.two_funds / दो योजनाओं में.*शेयर समान|दो फंड की साझा होल्डिंग|जोड़ी में कितना दोहराव|फंड.*और फंड.*ओवरलैप|दो फंड का साझा निवेश|दो योजना के समान शेयर|दो फंड में दोहराव|फंड जोड़ी का ओवरलैप / do yojanao mein.*share saman|do fund ki sajha holding|jodi mein kitna dohrav|fund.*aur fund.*overlap|do fund ka sajha nivesh|do yojana ke saman share|do fund mein dohrav|fund jodi ka overlap
overlap.all_funds / पूरे पोर्टफोलियो में कितना दोहराव|सभी होल्डिंग में समान शेयर|सारे फंड एक जैसे शेयर|सभी योजनाओं का कुल ओवरलैप|पूरे पोर्टफोलियो का दोहराव|सभी फंड के साझा शेयर|कुल ओवरलैप|पोर्टफोलियो का साझा निवेश / poore portfolio mein kitna dohrav|sabhi holding mein saman share|sare fund ek jaise share|sabhi yojanao ka kul overlap|poore portfolio ka dohrav|sabhi fund ke sajha share|kul overlap|portfolio ka sajha nivesh
overlap.sector / बैंकिंग में मेरा कितना निवेश|उद्योग के हिसाब से निवेश|सेक्टर में मेरा कितना पैसा|सेक्टर के भार|उद्योग में हिस्सेदारी|सेक्टर का बँटवारा|सेक्टर अनुसार निवेश|उद्योग का जोखिम हिस्सा / banking mein mera kitna nivesh|udyog ke hisab se nivesh|sector mein mera kitna paisa|sector ke bhar|udyog mein hissedari|sector ka bantwara|sector anusar nivesh|udyog ka jokhim hissa
overlap.stock / परोक्ष रूप से मेरा कितना|एक कंपनी में मेरा निवेश|शेयर में मेरी कुल होल्डिंग|शेयर में मेरा कितना पैसा|कंपनी में कुल हिस्सा|अप्रत्यक्ष शेयर निवेश|एक शेयर का जोखिम|शेयर अनुसार निवेश / paroksh roop se mera kitna|ek company mein mera nivesh|share mein meri kul holding|share mein mera kitna paisa|company mein kul hissa|apratyaksh share nivesh|ek share ka jokhim|share anusar nivesh
costs.regular_vs_direct / रेगुलर प्लान का अतिरिक्त खर्च|रेगुलर और डायरेक्ट की फीस|डायरेक्ट रूप में शुल्क|प्लान के कमीशन का अंतर|डायरेक्ट की फीस बचत|रेगुलर का कमीशन|प्लान लागत तुलना|डिस्ट्रिब्यूटर का खर्च / regular plan ka atirikt kharcha|regular aur direct ki fees|direct roop mein shulk|plan ke commission ka antar|direct ki fees bachat|regular ka commission|plan lagat tulna|distributor ka kharch
costs.expense / सारे फंड की फीस|पोर्टफोलियो का कुल सालाना खर्च|फंड के संयुक्त शुल्क|सभी होल्डिंग की व्यय लागत|कुल वार्षिक शुल्क|फंड की कुल फीस|पोर्टफोलियो की फीस|सभी फंड का खर्च / sare fund ki fees|portfolio ka kul salana kharch|fund ke sanyukt shulk|sabhi holding ki vyay lagat|kul varshik shulk|fund ki kul fees|portfolio ki fees|sabhi fund ka kharch
costs.exit_load_today / आज निकासी शुल्क|अभी कितना एग्जिट लोड|आज का निकास शुल्क|आज निकालने पर.*कटौती|आज की निकासी लागत|अभी का एग्जिट शुल्क|आज का एग्जिट लोड|आज बेचने का शुल्क / aaj nikasi shulk|abhi kitna exit load|aaj ka nikas shulk|aaj nikalne par.*katauti|aaj ki nikasi lagat|abhi ka exit shulk|aaj ka exit load|aaj bechne ka shulk
tax.gains_this_year / इस साल कितना करयोग्य लाभ|चालू वित्त वर्ष के लाभ|इस वर्ष कितना पूँजीगत लाभ|इस वित्त वर्ष का प्राप्त मुनाफा|चालू साल का मुनाफा|इस वर्ष के कैपिटल गेन|साल का करयोग्य लाभ|वित्त वर्ष का दर्ज लाभ / is saal kitna karyogya labh|chalu vitt varsh ke labh|is varsh kitna punjigat labh|is vitt varsh ka prapt munafa|chalu saal ka munafa|is varsh ke capital gain|saal ka karyogya labh|vitt varsh ka darj labh
tax.allowance_left / करमुक्त लाभ सीमा बाकी|बची पूँजीगत लाभ छूट|टैक्स सीमा में कितना बाकी|छूट इस्तेमाल नहीं|बची कर सीमा|टैक्स की बाकी छूट|अप्रयुक्त कर छूट|शेष करमुक्त रकम / karmukt labh seema baki|bachi punjigat labh chhoot|tax seema mein kitna baki|chhoot istemal nahi|bachi kar seema|tax ki baki chhoot|aprayukt kar chhoot|shesh karmukt rakam
tax.lots / कर के लिए खरीद लॉट|यूनिट की किस खेप पर.*कर|लॉट अनुसार पूँजीगत लाभ|खेप की कर स्थिति|खरीद के टैक्स लॉट|लॉट की कर गणना|यूनिट की खेप का टैक्स|खेप अनुसार लाभ / kar ke liye kharid lot|unit ki kis khep par.*kar|lot anusar punjigat labh|khep ki kar sthiti|kharid ke tax lot|lot ki kar ganana|unit ki khep ka tax|khep anusar labh
tax.turning_long_term / यूनिट जल्द दीर्घकालिक|अल्पकालिक होल्डिंग अवधि कब खत्म|दीर्घकालिक होने वाली खेप|खरीद आगे लॉन्ग टर्म|लॉन्ग टर्म बनने की तारीख|दीर्घकालिक कर पात्रता|कब यूनिट दीर्घकालिक|अगली लॉन्ग टर्म खेप / unit jald dirghkalik|alpkalik holding avadhi kab khatm|dirghkalik hone wali khep|kharid aage long term|long term banne ki tarikh|dirghkalik kar patrata|kab unit dirghkalik|agli long term khep
tax.sale_what_if / रकम को बेचने पर.*टैक्स|काल्पनिक निकासी का कर|निकालने पर कितना कर|निकासी का टैक्स अनुमान|बेचने की कर गणना|बिक्री पर संभावित कर|काल्पनिक बिक्री टैक्स|रिडेम्पशन का टैक्स / rakam ko bechne par.*tax|kalpanik nikasi ka kar|nikalne par kitna kar|nikasi ka tax anuman|bechne ki kar ganana|bikri par sambhavit kar|kalpanik bikri tax|redemption ka tax
tax.report / पूँजीगत लाभ विवरण डाउनलोड|कर का सारांश|सालाना कर दस्तावेज|टैक्स एक्सपोर्ट|कर रिपोर्ट डाउनलोड|कैपिटल गेन रिपोर्ट|कर का विवरण पत्र|सालाना टैक्स फाइल / punjigat labh vivaran download|kar ka saransh|salana kar dastavez|tax export|kar report download|capital gain report|kar ka vivaran patra|salana tax file
explore.find / नाम से योजना खोज|म्यूचुअल फंड खोजने|बाजार में फंड ढूँढ|नई निवेश योजना खोज|फंड की खोज|योजना खोज|स्कीम ढूँढ|फंड नाम खोज / naam se yojana khoj|mutual fund khojne|bazaar mein fund dhoondh|nayi nivesh yojana khoj|fund ki khoj|yojana khoj|scheme dhoondh|fund naam khoj
explore.filter / शर्तों से फंड छाँट|कैटेगरी और जोखिम से योजनाएँ छाँट|फिल्टर से मिलते फंड|फंड सूची पर मापदंड|फंड की छँटाई|फंड फिल्टर|शर्त वाले फंड|मानदंड अनुसार योजना / sharton se fund chhant|category aur jokhim se yojanaye chhant|filter se milte fund|fund suchi par mapdand|fund ki chhantai|fund filter|shart wale fund|mandand anusar yojana
explore.compare / योजनाओं को साथ रखकर|hdfc और sbi की तुलना|इन फंड में अंतर|योजनाओं का तुलनात्मक विवरण|फंड तुलना तालिका|योजना के बीच फर्क|फंड को आमने सामने|दो फंड की तुलना / yojanao ko saath rakhkar|hdfc aur sbi ki tulna|in fund mein antar|yojanao ka tulnatmak vivaran|fund tulna talika|yojana ke beech fark|fund ko aamne saamne|do fund ki tulna
explore.similar / योजना के विकल्प|फंड जैसे अन्य फंड|मिलती दूसरी योजनाएँ|समान कौन सी योजनाएँ|मिलते जुलते फंड|फंड के विकल्प|समान योजनाएँ|साथी फंड / yojana ke vikalp|fund jaise anya fund|milti dusri yojanaye|saman kaun si yojanaye|milte julte fund|fund ke vikalp|saman yojanaye|saathi fund
explore.category / श्रेणी का क्या अर्थ|फंड प्रकार समझाओ|योजना की श्रेणी|फंड का वर्गीकरण|कैटेगरी का अर्थ|फंड श्रेणी का विवरण|योजना का प्रकार|कैटेगरी का परिचय / shreni ka kya arth|fund prakar samjhao|yojana ki shreni|fund ka vargikaran|category ka arth|fund shreni ka vivaran|yojana ka prakar|category ka parichay
explore.holds_stock / कौन सी योजना.*निवेश करती|रखने वाले फंड खोज|किस फंड के पोर्टफोलियो में.*कंपनी|शेयर वाले म्यूचुअल फंड|कंपनी रखने वाले फंड|शेयर वाले फंड|किस योजना में यह शेयर|स्टॉक धारक फंड / kaun si yojana.*nivesh karti|rakhne wale fund khoj|kis fund ke portfolio mein.*company|share wale mutual fund|company rakhne wale fund|share wale fund|kis yojana mein yeh share|stock dharak fund
assets.gold / सोना कितने का|पास का सोना|स्वर्ण की कीमत|सोने की संपत्ति|मेरा स्वर्ण|मेरे सोने का मूल्य|सोने की होल्डिंग|गोल्ड विवरण / sona kitne ka|paas ka sona|swarn ki keemat|sone ki sampatti|mera swarn|mere sone ka mulya|sone ki holding|gold vivaran
assets.property / अचल संपत्ति का मूल्य|दर्ज मकान|प्रॉपर्टी का विवरण|जमीन की कीमत|मकान का मूल्य|मेरी जमीन|अचल संपत्ति सूची|प्रॉपर्टी की होल्डिंग / achal sampatti ka mulya|darj makan|property ka vivaran|zameen ki keemat|makan ka mulya|meri zameen|achal sampatti suchi|property ki holding
assets.debt / सावधि जमा और बॉन्ड|डेट संपत्ति|निश्चित आय होल्डिंग|म्यूचुअल फंड के बाहर की जमा|मेरी एफडी|बॉन्ड होल्डिंग|जमा की होल्डिंग|डेट निवेश सूची / savadhi jama aur bond|debt sampatti|nishchit aay holding|mutual fund ke bahar ki jama|meri fd|bond holding|jama ki holding|debt nivesh suchi
assets.maturity / जमा परिपक्व|बॉन्ड की परिपक्वता|निवेश मैच्योर होने वाले|परिपक्वता का कार्यक्रम|जमा की अंतिम तारीख|अगली मैच्योरिटी|बॉन्ड कब परिपक्व|एफडी मैच्योरिटी / jama paripakva|bond ki paripakvata|nivesh mature hone wale|paripakvata ka karyakram|jama ki antim tarikh|agli maturity|bond kab paripakva|fd maturity
assets.missing / संपत्ति से क्या बाहर|कुल में नहीं गिने निवेश|संपत्ति दर्ज नहीं|कुल संपत्ति में क्या छूटा|गिनती से बाहर संपत्ति|छूटे निवेश|नहीं जुड़ी संपत्ति|अनगिने निवेश / sampatti se kya bahar|kul mein nahi gine nivesh|sampatti darj nahi|kul sampatti mein kya chhoota|ginti se bahar sampatti|chhoote nivesh|nahi judi sampatti|angine nivesh
records.folio_health / फोलियो विवरण में समस्या|फोलियो रिकॉर्ड की स्थिति|फोलियो डेटा की दिक्कत|फोलियो की जानकारी अधूरी|फोलियो जाँच|फोलियो में खामी|फोलियो विवरण की कमी|फोलियो का स्वास्थ्य / folio vivaran mein samasya|folio record ki sthiti|folio data ki dikkat|folio ki jankari adhoori|folio jaanch|folio mein khami|folio vivaran ki kami|folio ka swasthya
records.freshness / आयातित डेटा की उम्र|आखिरी स्टेटमेंट कब|पोर्टफोलियो रिकॉर्ड कितना पुराना|स्टेटमेंट का डेटा ताजा|डेटा की ताजगी|पिछला आयात कब|रिकॉर्ड की तारीख|पुराना स्टेटमेंट / aayatit data ki umr|aakhri statement kab|portfolio record kitna purana|statement ka data taza|data ki tazgi|pichla aayat kab|record ki tarikh|purana statement
records.journal / डायरी के नोट|निवेश डायरी की प्रविष्टियाँ|डायरी में क्या लिखा|निजी नोट|मेरी डायरी खोल|जर्नल की प्रविष्टि|निवेश नोट पढ़|पुराने निजी नोट / diary ke note|nivesh diary ki pravishtiyan|diary mein kya likha|niji note|meri diary khol|journal ki pravishti|nivesh note padh|purane niji note
records.vault / सहेजा दस्तावेज|वॉल्ट में फाइल|रखे कागज|अपलोड किया दस्तावेज|मेरे दस्तावेज|वॉल्ट का रिकॉर्ड|सहेजी फाइल|कागज की खोज / saheja dastavez|vault mein file|rakhe kagaz|upload kiya dastavez|mere dastavez|vault ka record|saheji file|kagaz ki khoj
records.family / घर में कौन सदस्य|परिवार के सदस्य|घर के सदस्यों की सूची|रिश्तेदार जुड़े|मेरा परिवार दिखाओ|घर के लोग|जुड़े सदस्य|परिवार की सूची / ghar mein kaun sadasya|parivar ke sadasya|ghar ke sadasyon ki suchi|rishtedar jude|mera parivar dikhao|ghar ke log|jude sadasya|parivar ki suchi
explain.term / एक्सआईआरआर का अर्थ|एनएवी आसान भाषा|सीएजीआर की परिभाषा|एग्जिट लोड का मतलब|शब्द का अर्थ|निवेश शब्द समझाओ|वित्तीय परिभाषा|इस शब्द का मतलब / xirr ka arth|nav aasan bhasha|cagr ki paribhasha|exit load ka matlab|shabd ka arth|nivesh shabd samjhao|vittiya paribhasha|is shabd ka matlab
explain.how_calculated / संख्या तक कैसे पहुँचे|आँकड़े के पीछे का हिसाब|इस्तेमाल सूत्र|परिणाम कैसे निकाला|गणना का तरीका|आँकड़ा कैसे बना|हिसाब का सूत्र|गणित समझाओ / sankhya tak kaise pahunche|aankde ke peeche ka hisab|istemal sutra|parinam kaise nikala|ganana ka tarika|aankda kaise bana|hisab ka sutra|ganit samjhao
explain.app_help / स्टेटमेंट कहाँ आयात|ऐप की भाषा कैसे|स्क्रीन को चलाने में मदद|unifolio कैसे इस्तेमाल|ऐप में मदद|ऐप चलाना सिखाओ|स्क्रीन का रास्ता|भाषा बदलने का तरीका / statement kahan aayat|app ki bhasha kaise|screen ko chalane mein madad|unifolio kaise istemal|app mein madad|app chalana sikhao|screen ka rasta|bhasha badalne ka tarika
explain.why_moved / योजना का एनएवी क्यों|फंड के दाम बढ़ने का कारण|योजना की कीमत के बदलाव का कारण|फंड का एनएवी अलग क्यों|एनएवी बदलने की वजह|फंड भाव का कारण|दाम क्यों गिरा|फंड कीमत का असर / yojana ka nav kyun|fund ke daam badhne ka karan|yojana ki keemat ke badlav ka karan|fund ka nav alag kyun|nav badalne ki wajah|fund bhav ka karan|daam kyun gira|fund keemat ka asar
"""
PHRASES_HI = {}
PHRASES_ROMAN = {}
for _row in _GROUPS.strip().splitlines():
    _key, _hi, _roman = _row.split(' / ')
    PHRASES_HI[_key] = tuple(_hi.split('|'))
    PHRASES_ROMAN[_key] = tuple(_roman.split('|'))
    PATTERNS[_key] += '|' + _hi + '|' + _roman

_ANCHORS = {
 'portfolio.total_value': r'सारे पैसे.*जोड़|निवेश.*आज.*मूल्य|फंड कितने रुपये|पूरी दौलत|saare paise.*jod|nivesh.*aaj.*mulya|fund kitne rupaye|poori daulat',
 'portfolio.change_explained': r'कुल निवेश घटा|पोर्टफोलियो बढ़ा कैसे|पूरी रकम.*फर्क|बाजार का योगदान|kul nivesh ghata|portfolio badha kaise|poori rakam.*fark|bazaar ka yogdan',
 'portfolio.returns': r'पूरे निवेश.*कमाया|निवेश का लाभ प्रतिशत|मिलाजुला रिटर्न|पोर्टफोलियो ने कितना कमाया|poore nivesh.*kamaya|nivesh ka labh pratishat|milajula return|portfolio ne kitna kamaya',
 'portfolio.allocation': r'संपत्ति किस वर्ग|पैसे का विभाजन|निवेश का वितरण|पूंजी का किसमें|sampatti kis varg|paise ka vibhajan|nivesh ka vitaran|poonji ka kismein',
 'portfolio.holdings': r'खाते में कौन से निवेश|फंड की पूरी सूची|मेरी योजनाएं|पास के निवेश|khate mein kaun se nivesh|fund ki poori suchi|meri yojnayein|paas ke nivesh',
 'portfolio.movers': r'(?:लाभ|नुकसान) में आगे|बढ़ने गिरने वाले फंड|दिन के सबसे बड़े उतार|(?:labh|nuksan) mein aage|badhne girne wale fund|din ke sabse bade utar',
 'portfolio.money_in_out': r'लगाया कितना वापस|आने जाने वाली रकम|खरीद बनाम निकासी|पैसा अंदर बाहर|lagaya kitna wapas|aane jaane wali rakam|kharid banam nikasi|paisa andar bahar',
 'portfolio.benchmark_gap': r'इंडेक्स से मेरे रिटर्न|सूचकांक और पोर्टफोलियो|बेंचमार्क से मेरी कमाई|निफ्टी के सापेक्ष|index se mere return|suchkank aur portfolio|benchmark se meri kamai|nifty ke sapeksh',
 'fund.facts': r'योजना के बारे में|इस फंड का विवरण|योजना की बुनियादी|यह कौन सा फंड|yojana ke bare mein|is fund ka vivaran|yojana ki buniyadi|yeh kaun sa fund',
 'fund.returns': r'योजना ने कितना कमाया|फंड ने पहले.*प्रदर्शन|योजना का पिछला प्रतिफल|फंड के बीते रिटर्न|yojana ne kitna kamaya|fund ne pehle.*pradarshan|yojana ka pichla pratiphal|fund ke beete return',
 'fund.risk': r'योजना में कितना जोखिम|फंड का उतार चढ़ाव|योजना पहले कितनी गिरी|फंड का रिस्क|yojana mein kitna jokhim|fund ka utar chadhav|yojana pehle kitni giri|fund ka risk',
 'fund.holds': r'योजना किन शेयरों|फंड कौन सी कंपनियां|योजना के निवेश कहां|फंड के शेयर की सूची|yojana kin share|fund kaun si companiyan|yojana ke nivesh kahan|fund ke share ki suchi',
 'fund.manager': r'योजना कौन चलाता|कौन संभालता.*फंड|योजना के प्रबंधक|फंड को चलाने वाले|yojana kaun chalata|kaun sambhalta.*fund|yojana ke prabandhak|fund ko chalane wale',
 'fund.costs': r'योजना की सालाना फीस|फंड का टीईआर|योजना कितना शुल्क|फंड का खर्च अनुपात|yojana ki salana fees|fund ka ter|yojana kitna shulk|fund ka kharch anupat',
 'fund.changes': r'फंड की नीति.*नया|योजना में हाल.*बदला|फंड की संरचना.*बदलाव|योजना के प्रबंधन.*बदलाव|fund ki niti.*naya|yojana mein haal.*badla|fund ki sanrachna.*badlav|yojana ke prabandhan.*badlav',
 'sips.list': r'सिप चालू|मासिक निवेश योजना|नियमित किस्तें|चल रही एसआईपी|sip chalu|masik nivesh yojana|niyamit kistein|chal rahi sip',
 'sips.missed': r'किस्त नहीं कटी|असफल एसआईपी|सिप छूटी|नहीं भरी मासिक|kist nahi kati|asafal sip|sip chhooti|nahi bhari masik',
 'sips.history': r'भरी सिप का हिसाब|एसआईपी भुगतान की तारीख|किस्तों का इतिहास|पहले कटी.*सिप|bhari sip ka hisab|sip bhugtan ki tarikh|kiston ka itihas|pehle kati.*sip',
 'sips.find_transaction': r'वाली खरीद खोजो|भुगतान का लेनदेन|निकासी की प्रविष्टि|सौदा खोजना|wali kharid khojo|bhugtan ka lenden|nikasi ki pravishti|sauda khojna',
 'sips.payouts': r'लाभांश मिला|आईडीसीडब्ल्यू भुगतान|बांटी गई आय|डिविडेंड की जमा|labhansh mila|idcw bhugtan|baanti gayi aay|dividend ki jama',
 'overlap.two_funds': r'दोनों योजनाओं के समान|दो फंड का दोहराव|जोड़ी की साझा|दो योजनाओं में एक जैसे|dono yojana ke saman|do fund ka dohrav|jodi ki saajha|do yojana mein ek jaise',
 'overlap.all_funds': r'पूरे पोर्टफोलियो में दोहराव|सारे निवेश में समान|सभी योजनाओं की साझा|हर फंड का ओवरलैप|poore portfolio mein dohrav|saare nivesh mein saman|sabhi yojana ki saajha|har fund ka overlap',
 'overlap.sector': r'बैंकिंग में कितना|उद्योग के अनुसार|सेक्टर में कितनी|क्षेत्रवार होल्डिंग|banking mein kitna|udyog ke anusar|sector mein kitni|kshetrawar holding',
 'overlap.stock': r'में मेरा कुल निवेश|फंड से.*कितनी रखी|कंपनी में मेरी हिस्सेदारी|शेयर का अप्रत्यक्ष|mein mera kul nivesh|fund se.*kitni rakhi|company mein meri hissedari|share ka apratyaksh',
 'costs.regular_vs_direct': r'रेगुलर पर अतिरिक्त|डायरेक्ट से शुल्क|प्लान की कमीशन|रेगुलर की ज्यादा लागत|regular par atirikt|direct se shulk|plan ki commission|regular ki jyada lagat',
 'costs.expense': r'सारे फंड की फीस|पोर्टफोलियो का कुल शुल्क|सभी योजनाओं का सालाना खर्च|मिलाजुला टीईआर|saare fund ki fees|portfolio ka kul shulk|sabhi yojana ka salana kharch|milajula ter',
 'costs.exit_load_today': r'अभी निकासी का शुल्क|आज रिडेम्पशन की पेनल्टी|वर्तमान एग्जिट लोड|आज की निकासी लागत|abhi nikasi ka shulk|aaj redemption ki penalty|vartaman exit load|aaj ki nikasi lagat',
 'tax.gains_this_year': r'चालू वित्त वर्ष.*लाभ|वर्ष की वास्तविक पूंजी|वित्त वर्ष.*बुक किया लाभ|साल का करयोग्य|chalu vitt varsh.*labh|varsh ki vastavik poonji|vitt varsh.*book kiya labh|saal ka karyogya',
 'tax.allowance_left': r'कर छूट शेष|पूंजी लाभ की बची|छूट इस्तेमाल नहीं|करमुक्त सीमा.*बाकी|kar chhoot shesh|poonji labh ki bachi|chhoot istemal nahi|karmukt seema.*baki',
 'tax.lots': r'खरीद बैच का कर|लॉट अनुसार पूंजी|खरीद समूह का टैक्स|लॉट की कर स्थिति|kharid batch ka kar|lot anusar poonji|kharid samooh ka tax|lot ki kar sthiti',
 'tax.turning_long_term': r'लॉट कब दीर्घकालिक|लंबी अवधि के नजदीक|खरीद कब लॉन्ग टर्म|शॉर्ट टर्म से लॉन्ग टर्म|lot kab dirghkalik|lambi avadhi ke nazdik|kharid kab long term|short term se long term',
 'tax.sale_what_if': r'निकालने पर कर|बेचने का टैक्स|बिक्री पर कर|निकासी हो तो टैक्स|nikalne par kar|bechne ka tax|bikri par kar|nikasi ho toh tax',
 'tax.report': r'पूंजी लाभ रिपोर्ट|कर विवरण डाउनलोड|सालाना कर फाइल|टैक्स का दस्तावेज|poonji labh report|kar vivaran download|salana kar file|tax ka dastavez',
 'explore.find': r'नाम की योजना खोज|बाजार में.*फंड ढूंढ|योजना के नाम से खोज|म्यूचुअल फंड तलाश|naam ki yojana khoj|bazaar mein.*fund dhoondh|yojana ke naam se khoj|mutual fund talash',
 'explore.filter': r'शर्तों से योजना छांट|मानदंड से फंड|स्कीम सूची पर फिल्टर|फंड छंटाई|sharton se yojana chhant|mandand se fund|scheme suchi par filter|fund chhantai',
 'explore.compare': r'दोनों फंड कैसे अलग|योजनाओं को साथ|स्कीम की तुलना|म्यूचुअल फंड का अंतर|dono fund kaise alag|yojana ko saath|scheme ki tulna|mutual fund ka antar',
 'explore.similar': r'मिलती योजनाएं|फंड के विकल्प|तरह के दूसरे फंड|स्कीम जैसे साथी|milti yojnayein|fund ke vikalp|tarah ke doosre fund|scheme jaise saathi',
 'explore.category': r'कैप श्रेणी|कैप का वर्ग|किस तरह का फंड|योजना की श्रेणी|cap shreni|cap ka varg|kis tarah ka fund|yojana ki shreni',
 'explore.holds_stock': r'शेयर रखने वाली योजनाएं|निवेश वाले म्यूचुअल फंड|कंपनी वाले फंड|स्टॉक किस योजना|share rakhne wali yojana|nivesh wale mutual fund|company wale fund|stock kis yojana',
 'assets.gold': r'दर्ज सोने का मूल्य|गोल्ड कितना|स्वर्ण निवेश|सोने की सूची|darj sone ka mulya|gold kitna|swarn nivesh|sone ki suchi',
 'assets.property': r'मकानों की कीमत|दर्ज अचल संपत्ति|प्लॉट का मूल्य|प्रॉपर्टी कितने की|makanon ki keemat|darj achal sampatti|plot ka mulya|property kitne ki',
 'assets.debt': r'दर्ज जमा|बॉन्ड और एफडी|स्थिर आय निवेश|जमा खातों की रकम|darj jama|bond aur fd|sthir aay nivesh|jama khaton ki rakam',
 'assets.maturity': r'एफडी कब पूरी|मैच्योर होने वाले बॉन्ड|निवेश की परिपक्व तारीख|अगली जमा की मैच्योरिटी|fd kab poori|mature hone wale bond|nivesh ki paripakva tarikh|agli jama ki maturity',
 'assets.missing': r'कुल से बाहर निवेश|निवेश दर्ज नहीं|कौन सी संपत्ति नहीं|छूटी हुई संपत्ति|kul se bahar nivesh|nivesh darj nahi|kaun si sampatti nahi|chhooti hui sampatti',
 'records.folio_health': r'फोलियो की त्रुटियां|फोलियो में सुधार|फोलियो का रिकॉर्ड पूरा|फोलियो की समस्या|folio ki trutiyan|folio mein sudhar|folio ka record poora|folio ki samasya',
 'records.freshness': r'रिकॉर्ड आखिरी बार|आयात किया डेटा|कैस डेटा कितना|नवीनतम स्टेटमेंट|record aakhri baar|aayat kiya data|cas data kitna|navintam statement',
 'records.journal': r'लिखे हुए निवेश नोट|फैसलों की डायरी|जर्नल के नोट|डायरी में दर्ज|likhe hue nivesh note|faislon ki diary|journal ke note|diary mein darj',
 'records.vault': r'अपलोड किए कागज|रखी हुई फाइल|वॉल्ट में दस्तावेज|सहेजे कागज|upload kiye kagaz|rakhi hui file|vault mein dastavez|saheje kagaz',
 'records.family': r'घर के सभी व्यक्ति|खाते से जुड़े लोग|पंजीकृत पारिवारिक|परिवार में कौन|ghar ke sabhi vyakti|khate se jude log|panjikrit parivarik|parivar mein kaun',
 'explain.term': r'(?:सीएजीआर|एनएवी|एक्सआईआरआर).*(?:मतलब|क्या होता|समझा)|शब्द का मतलब|(?:cagr|nav|xirr).*(?:matlab|kya hota|samjha)|shabd ka matlab',
 'explain.how_calculated': r'यह कैसे निकाला|आंकड़े का गणित|संख्या का स्रोत|गणना कैसे की|yeh kaise nikala|aankde ka ganit|sankhya ka srot|ganana kaise ki',
 'explain.app_help': r'कैस कहां अपलोड|भाषा बदलने में|स्क्रीन का उपयोग|स्टेटमेंट आयात का बटन|cas kahan upload|bhasha badalne mein|screen ka upyog|statement aayat ka button',
 'explain.why_moved': r'एनएवी गिरने की वजह|स्कीम की कीमत का फर्क|फंड महंगा क्यों|एनएवी बढ़ा.*वजह|nav girne ki wajah|scheme ki keemat ka fark|fund mehnga kyun|nav badha.*wajah',
}
for _key, _anchors in _ANCHORS.items():
    PATTERNS[_key] += '|' + _anchors

_SHORT = {
    'portfolio.total_value': r'(?:मेरा पैसा|पोर्टफोलियो)\s+(?:कितना|कितने|दिखाओ)|हमारा पोर्टफोलियो|(?:mera paisa|portfolio)\s+(?:kitna|kitne|dikhao)|dikhao\s+portfolio|दिखाओ\s+पोर्टफोलियो',
    'portfolio.holdings': r'होल्डिंग्स.{0,15}दिखाओ|holdings.{0,15}dikhao',
    'portfolio.returns': r'पोर्टफोलियो.{0,15}रिटर्न|portfolio.{0,15}return',
    'portfolio.allocation': r'एसेट एलोकेशन',
    'portfolio.money_in_out': r'जमा और निकाला पैसा|jama aur nikala paisa',
    'sips.list': r'(?:मेरी|मासिक).{0,10}(?:SIP|सिप)|meri sip|monthly sip',
    'sips.missed': r'(?:SIP|सिप).{0,12}छूट|sip.{0,12}miss',
    'assets.gold': r'सोना.{0,15}(?:दिखाओ|कितन)|sona.{0,15}(?:dikhao|kitn)|दिखाओ\s+(?:मेरा\s+)?सोना|dikhao\s+(?:mera\s+)?sona',
    'assets.property': r'संपत्ति.{0,15}दिखाओ|property.{0,15}dikhao',
    'tax.lots': r'खरीद के लॉट|purchase lots',
    'tax.sale_what_if': r'(?:बेचने|bechne).{0,25}(?:टैक्स|tax)|कितना टैक्स लगेगा',
    'fund.manager': r'manager kaun|कौन चलाता|फंड.{0,12}मैनेजर',
}
for _key, _short in _SHORT.items():
    PATTERNS[_key] += '|' + _short
