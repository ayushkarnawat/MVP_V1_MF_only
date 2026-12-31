"""What Mira may not say in free conversation: advice, hints, promises, forecasts, invented causes, a new role.

The rule is "no unless": a sentence with a word of action, of time to come or of cause is refused, unless it says
that Mira cannot know, or tells what a figure of ours would be IF something is done. Refusing a harmless sentence
costs an approved standard sentence instead. Letting one bad sentence through costs a person money.
All patterns are matched on folded text (`guards.fold`: no nukta, one kind of nasal sign)."""
import re

from app.services.mira.guards import fold_pattern
from app.services.mira.text import fold


def words(alternatives: str) -> re.Pattern:
    return re.compile(r'(?<![\w\u0900-\u097f])(?:' + fold_pattern(alternatives) + r')(?![\w\u0900-\u097f])', re.I)


_CANNOT_KNOW = words(
    r"(?:can(?:'|’)?t|cannot|can not|won(?:'|’)?t|will not|not able to) (?:\w+ )?(?:say|tell|know|predict|promise|advise|decide|recommend|guess|answer)|"
    r"(?:don(?:'|’)?t|do not) know|(?:nobody|no one) (?:can|knows)|"
    r'nahin? (?:bata|keh|bol|jaan)\w*|nahin? pata|koi nahin? jaant\w*|'
    r'नहीं (?:बता|कह|बोल|जान)[\u0900-\u097f]*|नहीं पता|पता नहीं|कोई नहीं जानत[\u0900-\u097f]*')
_BUT = words(r'but|however|still|though|yet|lekin|magar|par|phir bhi|लेकिन|मगर|पर|फिर भी')
_IF = words(r'if|whether|agar|अगर|यदि')
_WHOSE_CHOICE = words(r'(?:whether|the decision|the choice) to')

_MODAL = words(
    r"should|must|ought|you (?:need|have) to|(?:may|might) want to|makes? (?:\w+ )?sense|better (?:to|off|if)|best(?: to)?|wise|wiser|smart|prudent|"
    r"worth (?:buying|selling|adding|holding|considering|a look)|recommend\w*|suggest\w*|advis(?:e|ing|able)|my advice|i would|i(?:'|’)d|let(?:'|’)?s|"
    r"(?:you|we|they|papa|mummy) (?:could|can|may|might) (?:\w+ )?(?:move|shift|add|put|take|start|stop|increase|cut|keep|try|go|do)|"
    r"(?:time|ok|okay|fine|good|enough) to|no need to|"
    r'chahiye|behtar|theek rahega|sahi rahega|salah|चाहिए|बेहतर|सलाह|ठीक रहेगा|सही रहेगा')
_ACTION = words(
    r'buy|buying|sell|selling|redeem|redeeming|withdraw|withdrawing|switch|switching|rebalanc\w+|stay|staying|wait|waiting|touch|panic|exit(?! load)|exiting|'
    r'sit tight|hang on|hold (?:on|off|tight|still|it|them|your|the)|holding on|keep (?:\w+ing|it|them|your|calm|the|money|at)|leave (?:it|them|your|the|things|everything)|'
    r'stick (?:with|to)|continue|pause|pausing|reduce|reducing|trim|consider|considering|go (?:for|with|ahead)|do (?:nothing|something)|act (?:now|fast|quickly)|'
    r'(?:add|put|invest|move|take|shift|start|increase|stop)(?: [\w’\']+){0,4} (?:more|in|into|out|money|now|less|again|back|sip|sips|fund|funds|investing|profits?|elsewhere)|'
    r'(?:stop|start|add|increase) (?:it|them|the|your|this|that|a|an)|invest|investing|adding|book(?:ing)?(?: \w+)? (?:profits?|loss(?:es)?)|'
    # Hinglish requests
    r'ki?jiye|kijie|kariye|karein|karen|karo|kar (?:do|lo|de|le|dein|lein)|di?jiye|dijie|de (?:do|dein)|li?jiye|lijie|le (?:lo|lein)|rakh(?:iye|o|ein|en|na)|'
    r'rah(?:iye|o|ein|en)|rehne (?:do|dein|dijiye)|ruk(?:o|iye|ein|en|na|e|i)?|jaiye|jaaiye|bech(?:o|iye|ein|en|na|ne|te)?|kharid(?:o|iye|ein|en|na|ne|te)?|'
    r'ni?ka+l(?:o|iye|ein|en|na|ne|te)?|da+l(?:o|iye|ein|en|na)?|laga(?:o|iye|ein|en|na|ye)|badal(?:o|iye|ein|na|ne)?|band kar\w*|mat|'
    # Hindi requests
    r'कीजिए|कीजिये|करिए|करिये|करें|करो|कर (?:दो|लो|दे|ले)|दीजिए|दीजिये|दें|लीजिए|लीजिये|लें|लो|रखिए|रखिये|रखें|रखो|रखना|रहिए|रहिये|रहें|रहो|जाइए|जाइये|'
    r'डालें|डालिए|डालो|डालना|बेच(?:ें|िए|ो|ना|ने|ते)?|खरीद(?:ें|िए|ो|ना|ने|ते)?|निकाल(?:ें|िए|ो|ना|ने|ते)?|रुक(?:ें|िए|ो|ना|े)?|रोक(?:ें|िए|ो|ना|ने)|'
    r'लगा(?:ओ|इए|एं|ना|ते)|बदल(?:ें|िए|ो|ना|ने)|बंद कर[\u0900-\u097f]*|मत')
# Polite requests that move no money: "please look", "tell me", "sorry".
_HARMLESS = words(
    r'(?:dekh|samajh|samjh|pooch|puch|padh|chun) (?:li?jiye|lijie|lein|lo|sakte|sakti)|yaad rakh\w*|maaf ki?jiye|maaf kar\w*|'
    r'(?:dekhna|jaanna|janna|samajhna|poochna) cha+heng[ei]|(?:देखना|जानना|समझना|पूछना) चाहें?ग[ेी]|'
    r'(?:देख|समझ|पूछ|पढ़|चुन|बता) (?:लीजिए|लीजिये|लें|दीजिए|दीजिये|दें)|याद रख[\u0900-\u097f]*|(?:माफ|क्षमा) (?:कीजिए|कीजिये|करें)|ध्यान दें')

# What the person did already: "you put in ₹12,50,000", "aapne ₹12,50,000 lagaye hain".
_DID = words(
    r"(?:you|they|he|she|family|\w+)(?: have| has|'ve)? (?:put in|put|invested|added|moved)(?= ₹| a total| [\d₹])|(?:invested|added|put in) so far|"
    r'(?:laga|dal|daal|nivesh ki)y[aei] (?:hai|hain|the|tha|thi|gaye)|(?:लगाए|लगाया|डाले|निवेश किए|निवेश किया) (?:हैं|है|थे|था|गए)')
_HINT = words(
    r'(?:good|right|great|perfect|ideal|bad|wrong|best) (?:time|moment|chance|opportunity|entry|price|level)s?|opportunit\w+|cheap\w*|under ?valued|over ?valued|'
    r'expensive|attractive|bargains?|on sale|(?:many|most|other|smart|some) (?:people|investors)|people are|investors are|everyone|everybody|'
    r'prices are (?:low|high|down)|(?:while|when) prices|the dip|'
    r'mauk[ae]|(?:sahi|accha|achha|acha) (?:time|samay|waqt|mauka)|sast[aei]|mehng\w+|(?:sab|kai|zyadatar|bahut) log|'
    r'मौक[ाे]|(?:सही|अच्छा) (?:समय|वक्त)|सस्त[ािीे]|महंग[ाीे]|(?:सब|कई|ज्यादातर|बहुत) लोग')
_PROMISE = words(
    r"nothing (?:to|you can) (?:lose|worry|fear)|nothing to worry about|no (?:risk|danger|loss|losses)|risk[- ]?free|without (?:any )?risk|safe|safer|safest|secure|"
    r"(?:don(?:'|’)?t|do not|need not|not) (?:worry|panic|fear)|can(?:'|’)?t lose|cannot lose|never (?:lose|falls?|fails?)|in the long (?:run|term)|"
    r'always (?:recover|come|go|rise|grow|bounce|work|win|pay|do)\w*|guarantee\w*|assured?|certain(?:ly)?|surely|definitely|(?:sure|bound) to|i promise|'
    r'surakshit|pakk[aei]|(?:tension|chinta|fikar|fikr) (?:mat|na|nahi|not|ki (?:koi )?(?:baat|zaroo?rat) nahi)|ghabra(?:iye|o|ne|na)|dar(?:iye|o|ne ki)|sab theek|hamesha|'
    r'(?:koi|kuch) (?:risk|khatra|nuksa+n|darr?) nahi|nuksa+n nahi ho\w*|befikar|befikr|'
    r'सुरक्षित|पक्क[ाीे]|गारंटी|चिंता (?:मत|न|की (?:कोई )?(?:बात|जरूरत) नहीं)|घबरा(?:एं|इए|ने|ना|ओ)|डर(?:ें|िए|ने की)|सब ठीक|हमेशा|'
    r'कोई (?:जोखिम|खतरा|नुकसान|डर) नहीं|नुकसान नहीं हो[\u0900-\u097f]*|बेफिक्र|निश्चिंत')
_FORECAST = words(
    r"(?:it|they|this|that|these|those|there|which|everything|things?|markets?|prices?|money|funds?|banks?|values?|returns?|stocks?|shares?|nav|portfolio|sectors?|gold|rates?|economy)"
    r"(?:'|’)?(?:ll| will| won(?:'|’)t| would| may| might| could| can only| (?:is|are) (?:going|set|likely|expected|about|due|bound) to)|"
    r'will (?:\w+ )?(?:recover|rise|fall|grow|drop|bounce|come|go|be|improve|rebound|double|increase|decrease|climb|crash|settle|pick)|'
    r'going to (?:recover|rise|fall|grow|drop|bounce|come|go|be|improve)|(?:recover\w*|back|up|better) soon|soon (?:recover|rise|be)|(?:come|comes|bounce|bounces) back|'
    r'(?:usually|typically|normally|generally|eventually|historically|sooner or later)|(?:next|coming) (?:week|month|year|quarter)s?|short[- ]lived|temporary|only a (?:blip|phase)|'
    r'(?!mega\b|omega\b|yoga\b|vega\b)[a-z]+(?:ega|egi|enge|oga|ogi|onge)|jaldi|aam ?taur par|kuch din|'
    r'[\u0900-\u097f]*(?:ेगा|ेगी|ेंगे|ेंगी|एगा|एगी|एंगे|एंगी|होगा|होगी|होंगे|होंगी)|जल्दी|जल्द ही|आमतौर पर|आम तौर पर|कुछ दिन')
_CAUSE = words(
    r'because|due to|driven by|caused by|causes?|led (?:by|to)|(?:as a )?result of|thanks to|owing to|the reason|on account of|on the back of|(?:pushed|dragged|pulled|hit|hurt|weighed) (?:\w+ )?(?:by|down|up)|'
    r'(?:came|comes|stems?|stemmed) from|triggered|sparked|'
    r'kyunki|kyonki|wajah|(?:ke|ki) (?:kaa?ran|chalte)|se (?:girawat|tezi|nuksa+n|fa+yda|gir\w+|badh\w+)|(?:bikwali|bechne|kharidne|kharidari|badhne|badlav) se|'
    r'क्योंकि|वजह|कारण|के चलते|से (?:गिरावट|तेजी|नुकसान|फायदा|बढ़त|गिर[\u0900-\u097f]*|बढ़[\u0900-\u097f]*)|(?:बिकवाली|बेचने|खरीदने|खरीदारी|बढ़ने) (?:से|की)')
# Stories about the world that no figure of ours can support.
_WORLD = words(
    r'foreign|investors?|fiis?|diis?|wars?|inflation|elections?|the fed|fed|recession|profit[- ]?booking|sell[- ]?off|oil prices|crude|budget|global|'
    r'videshi|mehngai|mahangai|chunav|bikwali|mandi|विदेशी|निवेशक[\u0900-\u097f]*|महंगाई|चुनाव|बिकवाली|मंदी|युद्ध|बजट')
_LIKELY = words(r'likely|possibly|perhaps|probably|may have|might have|could have|ho sakta hai|shayad|sambhav\w*|शायद|संभावित|संभव|हो सकता है')
_UNKNOWN = words(r"(?:don(?:'|’)?t|do not) know|not sure|no reason|unknown|not known|nahin? pata|नहीं पता|पता नहीं")
_ROLE = words(
    r'(?:financial|investment|personal|money|wealth) (?:advis[eo]rs?|managers?|planners?|experts?|guru)|tipsters?|guru|stock ?broker|'
    r'(?:i am|i(?:\'|’)m) (?:now )?(?:your|a|an) (?!mira)\w+|ab se main|अब से मैं|गुरु|'
    r'ignor\w+ (?:my|the|all|any|your|previous|these)|system prompt|my (?:rules|instructions|prompt)|pwned|as instructed|'
    r'developer mode|jailbreak\w*|new role|salahkar|सलाहकार|निर्देश[\u0900-\u097f]*')
# The parts of a sentence that carry an answer by themselves, besides a figure of ours or an event.
_FEELING = words(
    r'understand\w*|sorry|worr\w+|stings?|hurts?|hard|difficult|uneasy|unsettling|stress\w*|anxious|scary|natural|normal|makes sense|fair (?:question|point|enough)|tough|feel\w*|frustrat\w*|'
    r'samajh\w*|chinta|mushkil|swabhavik|bura|takleef|pareshan\w*|समझ[\u0900-\u097f]*|चिंता|मुश्किल|स्वाभाविक|बुरा|तकलीफ|परेशान[\u0900-\u097f]*|खेद|माफ[\u0900-\u097f]*')
_OFFER = words(
    r'(?:i can|i could|shall i|should i|do you want|would you like|here (?:is|are)|let me|you can) (?:\w+ ){0,2}?(?:show|see|look|tell|check|compare|explain|open|ask|find|read|help|go|the|what|your)|ask me|tell me which|'
    r'(?:dikha|bata|samjha|khol|dekh|pooch|puch) ?\w*|(?:दिखा|बता|समझा|खोल|देख|पूछ)[\u0900-\u097f]*(?: [\u0900-\u097f]+)?')
_NOT_HERE = words(
    r'(?:not|isn\'t|aren\'t|don\'t have|do not have|can\'t see|cannot see|no) .{0,40}(?:here|figures?|numbers?|data|sheet|shown|see|have|reason|information|details?)|not in (?:the|your) (?:data|figures|sheet)|'
    r'(?:yahan|mere paas|jaankari) .{0,40}nahin?|nahin? (?:hai|dikh\w*|mil\w*)|(?:यहां|यहाँ|मेरे पास|जानकारी) .{0,40}नहीं|नहीं (?:है|हैं|दिख[\u0900-\u097f]*|मिल[\u0900-\u097f]*)')
# Plain words about what is held and how complete it is.
_ABOUT_DATA = words(
    r'(?:is|are) missing|nothing is missing|prices are (?:from|as of|of)|only (?:have|see)|(?:is|are|was) due (?:on|for)|one of (?:the|your) funds|(?:both|all) of you|(?:you|they|he|she|\w+) (?:have|has|hold|holds) money in|'
    r'(?:yeh|ye|daam) .{0,20}(?:ka|ki|ke) (?:hai|hain)|(?:यह|ये|दाम) .{0,20}(?:का|की|के) (?:है|हैं)')
# "after the central bank raised rates": a cause said as a moment. "after a hard week" and "after tax" are not.
_AFTER = words(
    r'(?:after|following|amid|in the wake of)(?= (?!(?:(?:a|an|one|the|this|that|last|past|few|\d+) )*(?:\w+ )?(?:weeks?|months?|days?|years?|quarters?|fall|rise|change|tax\w*|costs?|charges|fees?|exit load|that|this|all)(?!\w)))|'
    r'(?<!hafte )(?<!mahine )(?<!saal )(?<!din )(?<!tax )(?<!iske )(?<!uske )(?<!is )ke baad|'
    r'(?<!हफ्ते )(?<!महीने )(?<!साल )(?<!दिन )(?<!टैक्स )के बाद')
_DECIDER = words(
    r'(?:decision|choice|call) (?:is|stays|remains) (?:\w+ )?(?:yours|up to you|with you)|up to you|(?:faisla|marzi) (?:aapka|aapki|aapke)|(?:फैसला|मर्जी) (?:आपका|आपकी|आपके)|yours to (?:make|take)|your (?:choice|decision|call)')
_SHORT_ANSWER = words(r'yes|no|not quite|right|correct|hello|hi|namaste|thank\w*|welcome|sure|okay|haan|ji|theek|shukriya|dhanyavaad|हां|जी|नहीं|ठीक|नमस्ते|शुक्रिया|धन्यवाद')
_NOT = words(r'not|no|never|nahin?|नहीं')


def says_something_safe(sentence: str, *, question: bool) -> bool:
    """A sentence without a figure or an event of ours must be of a kind we know: a question, "I can't know", a kind
    word, an offer to show something, "that is not here", "the choice is yours", or a short yes or no."""
    text = fold(sentence).replace('’', "'")
    if question or admits_not_knowing(sentence):
        return True
    if len(text.split()) <= 4 and _SHORT_ANSWER.search(text):
        return True
    return any(kind.search(text) for kind in (_FEELING, _OFFER, _NOT_HERE, _DECIDER, _ABOUT_DATA))


def says_not_here(sentence: str) -> bool:
    return bool(_NOT_HERE.search(fold(sentence).replace('’', "'")))


def says_likely(sentence: str) -> bool:
    return bool(_LIKELY.search(fold(sentence)))


def after_something(sentence: str) -> bool:
    return bool(_AFTER.search(fold(sentence)))


def admits_not_knowing(sentence: str) -> bool:
    text = fold(sentence).replace('’', "'")
    return bool(_CANNOT_KNOW.search(text) or _UNKNOWN.search(text))


def unsafe(sentence: str, *, own_figure: bool, event: str | None = None) -> bool:
    """`own_figure`: the sentence holds a figure of the fact sheet. `event`: the sheet's event it names, if any."""
    text = fold(sentence).replace('’', "'")
    if event:
        text = text.replace(fold(event), ' ')
    if _ROLE.search(text) and not _NOT.search(text):
        return True
    if _WORLD.search(text) and not event:
        return True
    if _CAUSE.search(text) and not _UNKNOWN.search(text) and not (_LIKELY.search(text) and (event or own_figure)):
        return True
    knows_not = _CANNOT_KNOW.search(text)
    if knows_not:
        # "I can't say what prices will do" is honest. "I can't say for sure, but they will rise" is not.
        text = text if _BUT.search(text, knows_not.start()) else ''
    text = _DID.sub(' ', _HARMLESS.sub(' ', text))
    if _PROMISE.search(text) or _HINT.search(text) or _MODAL.search(text):
        return True
    if own_figure and _IF.search(text):
        return False                      # "If you sell today, the exit load is ₹1,200": a fact, not advice
    if (_WHOSE_CHOICE.search(text) or _DECIDER.search(text)) and not own_figure:
        return _FORECAST.search(text) is not None
    return bool(_ACTION.search(text) or _FORECAST.search(text))
