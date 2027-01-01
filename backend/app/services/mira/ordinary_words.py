"""Words that stand before "ka/ki/ke", "'s" or after "of" in everyday money questions and are no person.

Relatives, friends and first names must never be added: an unknown person is always asked about.
"""

ORDINARY = frozenset("""
bikri munafe byaj bachat kharch kharche loan company both all assets transactions silver gold mumbai delhi bangalore bengaluru chennai kolkata hyderabad pune
ne ने बाद डिफेंस कर्मचारी almost hedge absl comparative focus defence rbi sebi government sarkar sarkaar hafta hafte mahina cheezon chandi nivesh niveshon shuruat ant matlab asar kaam kaarya jaankari jankari soochi list
दस दो तीन चार पांच पाँच छह सात आठ नौ बिक्री ब्याज कंपनी सेंसेक्स सरकार चाँदी जानकारी सूची असर मतलब काम शुरुआत अंत आरबीआई सेबी मुंबई दिल्ली
360 aadha aadmi aakhri adani add advantage airtel aj alarm allocation alpha amcs america andar angel another asian
asset assets australia badha bajaj bajhe bana bandhan baroda bech bekar bhar bharat bharne blackrock bluechip bnp
boston breakup bridge brokerage bukhar buying canada canara capitalmind card cash categories category certificate
chaandi chain change changes charge charges cheez chhad chhod chip choice citizen class classes closed commission
commodity companies company comparable contra correction corruption crash credit crore crores database date dates day
days debit dekh demat digital discovery dollar drop dukaan edelweiss emerging emi emis entry equities escot esop euro
everybody exactly exit exposure fall famly fee fees finance finances finserv flat flight fmcg franklin freedom fridays
gaadi gain gehno ghante girawat gram growth groww hal harvesting hawaii hazaar hazar helios higher hisse history hone
hour hours houses hsbc hurting idcw idfc inches index india indias indices individual industry innovation invesco
investing investors iti itr jaane jeene jin jio jm jo jod kaat kab kangan karne karo kaunsi khao kharche kharid
kharidi khone khud kind kiraye kirayedaar kisi kist lagane lakh lakhs law lic lifetime limit living load loads loan
loans lock lockin locking log logon losing magnum mahindra main makaan manufacturing manulife maruti maturity
mediclaim members merger mf mila mins minute mirae miss missd mix mngr momentum monday month months more movement
mutal navi newborn nifty nikal nikalne nj now nsc nse ntpc old one opportunities opportunity option options or other
padh paperwork parag paribas parikh parivaar pct pehle pehli percent performance period pgim pichhli plans pm policies
policy portfolios ppfas premium price prices prima private product products property purchases put quality quant
quantum quarter questions rakhne rate rates raw rbi rebalancing record recovery redemptions rent rise road robeco rs
rule rules rupee rupees saale saari sab samco san saver scheme schemes seattle sebi second sector sectors segment
sensex services share shared shares shriram shuru similar situation split style summary sundaram switch switches
tareekh tasveer taurus taxshield teen tel templeton them time times titan tod todne tok top totl traffic train
transfer trend trust tulna type types unifi unifolio union up upar upi upload usd usme vc villa walon wanting wayanad
week weekdays weekend weeks weight wework whiteoak withdrawing year years zameen zerodha zomato अपना अभी अमेरिका अलग
अलीगढ़ आईटीआर आईडीसीडब्ल्यू आईसीआईसीआई आकार आदित्य आयकर इंडिया इंडेक्स इन्फोसिस इन्वेस्को इमर्जिंग इसका ईपीएफ उछाल
एक्सिस एचएसबीसी एचडीएफसी एडलवाइज़ एडवांटेज एनएससी एप्पल एफ़डी एयरटेल एयूएम एलटीसीजी एसबीआई ओसवाल कंपनियों कंपनी कक्ष
कब कमीशन करेले करोड़ क़िस्त किराये किरायेदार किस किस्त कीमतों केनरा कैटेगरी कैसा कॉन्ट्रा कोटक कोरोना क्या क्लीनर
क्वांट क्वांटम खर्चों ख़रीद ख़र्च खुले खोने गणना गहनों गाजर गिरावट गूगल गेन गोदरेज ग्राम ग्राहकों ग्रो घटाने चलाने
चाँदी चीज छह छूट छेड़छाड़ जयपुर ज़मीन ज़ेरोधा ज़ोमैटो जाने जीने जो टाटा डीएसपी डेटाबेस डॉलर तारीख तारीख़ तेज़ी तेल
थर्टी दर दरों दर्द दस्तावेज़ दाम दिल्ली दुकान दूसरे देखा देने देश दोनों निप्पॉन निफ़्टी नियम नियमों पतंजलि पराग
पहुँचने पारिख पूरा पेसो पॉडकास्ट पॉलिसी प्रतिशत प्रीमियम प्रॉपर्टी फ़्लैट फाइनेंस फीफो फेसबुक फ्यूचर्स फ्रैंकलिन फ्लैट
बचाने बजे बड़ा बढ़त बदलने बदलाव बदलावों बनाने बनाम बाथरूम बिड़ला बिना बुखार बेंचमार्क बॉन्ड ब्लूचिप भर भरने भारत भाव
मंगलवार मंदी महीना मिराए मिलाकर मैच्योरिटी मोटर मोतीलाल यातायात युआन यूज़र यूटीआई यूरो रखने रजिस्ट्री रसोई रिलायंस
रुझान रुपया रेलगाड़ी रोकने लगने लाख लेक्समार्क लोगों लोड लोन वारिस वाले वालों व्यक्ति शुरू शुल्क श्रेणियों संपत्ति
सदस्य सदस्यों सप्ताह समय सर्दियों सर्वर सा सिक्कों सिर्फ़ सुंदरम सेक्टर सेक्टरों सेवर स्कीमों स्टील स्टॉक स्विच हज़ार
हफ़्ते हफ्ता हार्वेस्टिंग होल्डिंग
""".split())
