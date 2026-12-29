"""Fund sentences. Read common.py first. Hindi: checked and approved by the owner, 29 Dec 2026."""

TEXTS = {
    "fund.facts": {"en": ("{fund} is a {category} fund from {house}. It started on {started} and manages **{size}**.",), "hi": ("{fund}, {house} का {category} फंड है। यह {started} को शुरू हुआ और इसमें **{size}** हैं।",)},
    "fund.returns": {
        "en": ("{fund} returned **{value}** a year over {period}. Its category returned {category_value}.", "Over {period}, {fund} grew **{value}** a year, against {category_value} for its category.", "{fund}: **{value}** a year over {period}. Its category: {category_value}."),
        "hi": ("{period} में {fund} का सालाना रिटर्न **{value}** रहा। इसकी कैटेगरी का {category_value} रहा।", "{fund} {period} में सालाना **{value}** बढ़ा, और इसकी कैटेगरी {category_value}।", "{fund}: {period} में सालाना **{value}**। इसकी कैटेगरी: {category_value}।")},
    "fund.returns.too_new": {"en": ("{fund} is too new for returns over {period}. It started on {started}.",), "hi": ("{period} के रिटर्न के लिए {fund} अभी नया है। यह {started} को शुरू हुआ।",)},
    "fund.returns.past": {"en": ("Past returns do not tell you what comes next.",), "hi": ("पुराने रिटर्न से आगे का पता नहीं चलता।",)},
    "fund.risk": {"en": ("Over {period}, the largest fall of {fund} was **{fall}**. {recovery}",), "hi": ("{period} में {fund} की सबसे बड़ी गिरावट **{fall}** थी। {recovery}",)},
    "fund.risk.recovered": {"en": ("It came back in {months} months.",), "hi": ("यह {months} महीनों में वापस आया।",)},
    "fund.risk.not_recovered": {"en": ("It has not come back to that level yet.",), "hi": ("यह अभी उस स्तर पर वापस नहीं आया है।",)},
    "fund.holds": {"en": ("{fund} holds **{count}** shares and bonds. The largest is {largest}, {share}.",), "hi": ("{fund} में **{count}** शेयर और बॉन्ड हैं। सबसे बड़ा {largest} है, {share}।",)},
    "fund.manager": {"en": ("{fund} is managed by **{manager}** since {since}.",), "hi": ("{since} से {fund} के मैनेजर **{manager}** हैं।",)},
    "fund.costs": {
        "en": ("{fund} takes **{expense}** a year for its costs. On {who:s} {value}, that is about {rupees} a year.", "The yearly cost of {fund} is **{expense}**, about {rupees} on {who:s} {value}.", "Holding {fund} costs **{expense}** a year. For {who:s} {value} that is about {rupees}."),
        "hi": ("{fund} का सालाना ख़र्च **{expense}** है। {who:ke} {value} पर यह साल में लगभग {rupees} है।", "{fund} हर साल **{expense}** ख़र्च लेता है, यानी {who:ke} {value} पर लगभग {rupees}।", "{fund} रखने का ख़र्च साल में **{expense}** है। {who:ke} {value} पर लगभग {rupees}।")},
    "fund.changes": {"en": ("{count} things changed in {fund} since {since}.",), "hi": ("{since} से {fund} में {count} बातें बदली हैं।",)},
    "fund.changes.none": {"en": ("Nothing we track has changed in {fund} since {since}.",), "hi": ("{since} से {fund} में ऐसा कुछ नहीं बदला जिस पर हम नज़र रखते हैं।",)},
    "fund.missing": {"en": ("{house} has not published this yet: {fact}.",), "hi": ("{house} ने यह अभी प्रकाशित नहीं किया है: {fact}।",)},
    "fund.facts.short": {"en": ("{fund} is a {category} fund from {house}.",), "hi": ("{fund}, {house} का {category} फंड है।",)},
    "fund.returns.index": {"en": ("{fund} returned **{value}** a year over {period}. Its index, {benchmark}, returned {benchmark_value}.",), "hi": ("{period} में {fund} का सालाना रिटर्न **{value}** रहा। इसके इंडेक्स {benchmark} का {benchmark_value} रहा।",)},
    "fund.returns.alone": {"en": ("{fund} returned **{value}** a year over {period}.",), "hi": ("{period} में {fund} का सालाना रिटर्न **{value}** रहा।",)},
    "fund.returns.short": {"en": ("{fund} changed by **{value}** over {period}. This is not a yearly rate.",), "hi": ("{period} में {fund} में **{value}** का बदलाव हुआ। यह सालाना दर नहीं है।",)},
    "fund.risk.plain": {"en": ("Over {period}, the largest fall of {fund} was **{fall}**.",), "hi": ("{period} में {fund} की सबसे बड़ी गिरावट **{fall}** थी।",)},
    "fund.holds.bonds": {"en": ("{fund} holds mostly bonds. The largest is {largest}, {share}.",), "hi": ("{fund} में ज़्यादातर बॉन्ड हैं। सबसे बड़ा {largest} है, {share}।",)},
    "fund.manager.plain": {"en": ("{fund} is managed by **{manager}**.",), "hi": ("{fund} के मैनेजर **{manager}** हैं।",)},
    "fund.costs.not_held": {"en": ("{fund} takes **{expense}** a year for its costs.",), "hi": ("{fund} अपने ख़र्च के लिए साल में **{expense}** लेता है।",)},
    "fund.no_history": {"en": ("There is not enough price history of {fund} for this yet.",), "hi": ("इसके लिए {fund} के पुराने दाम अभी काफ़ी नहीं हैं।",)},
    "fund.no_price": {"en": ("There is no price for {fund} yet.",), "hi": ("{fund} का दाम अभी नहीं आया है।",)},
}
