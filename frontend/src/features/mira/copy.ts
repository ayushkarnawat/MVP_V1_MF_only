import type { Lang } from "./types";

export const MIRA_COPY: Record<Lang, {
  name: string;
  subtitle: string;
  testSubtitle: string;
  panelAriaLabel: string;
  closeAriaLabel: string;
  voiceAriaLabel: string;
  newChatAriaLabel: string;
  lookingAt: string;
  forWord: string;
  greeting: string;
  askAboutPage: string;
  askPlaceholder: string;
  followUpPlaceholder: string;
  askAriaLabel: string;
  sendAriaLabel: string;
  stopAriaLabel: string;
  quickModeNotice: string;
  notEnabledToast: string;
  consentNeededText: string;
  consentNeededLink: string;
  streamFailedText: string;
  tryAgain: string;
  scopeResetNotice: string;
  receiptTitle: string;
  receiptNotIncluded: string;
  receiptNewerData: string;
  receiptSavePdf: string;
  receiptClose: string;
  feedbackPrompt: string;
  feedbackYes: string;
  feedbackNo: string;
  feedbackThanks: string;
  feedbackReasons: readonly string[];
  defaultSuggestions: readonly string[];
  pageSuggestions: Record<"tax" | "overlap" | "vault" | "planning" | "mutual-funds", readonly string[]>;
  wholeFamily: string;
  weekTitle: string;
  undo: string;
  loading: string;
  receiptFailed: string;
  bothRightNoted: string;
  copyFailed: string;
  memoryChangeLabel: string;
  memorySave: string;
  undone: string;
  draftTitle: string;
  copyDraft: string;
  copiedDraft: string;
  draftNote: string;
  briefingTitle: string;
  closePopupAriaLabel: string;
  notUsefulToast: string;
  memoryConfirmedToast: string;
  memoryForgottenToast: string;
  memoryUpdatedToast: string;
  suggestionNotedToast: string;
  openItAgain: string;
  livesScenarioAriaLabel: string;
  livesCollege: string;
  livesHouse: string;
  livesCar: string;
  livesRetire: string;
  livesAll: string;
  livesNew: string;
  livesSavingEachMonth: string;
  livesTryThat: string;
  livesPickDot: string;
  livesSparkAriaLabel: string;
  livesUnlucky: string;
  livesMiddling: string;
  livesLucky: string;
  livesCostToday: string;
  livesWhen: string;
  livesCostByThen: string;
  livesYesShowMe: string;
  livesStartAgain: string;
  livesInputPlaceholder: string;
  livesOwnExamples: readonly string[];
  livesNotEnoughHistoryTitle: string;
  livesNotEnoughHistoryBody: string;
  livesCanvasAria: string;
  livesOwnAddedToast: string;
  livesKeepOneGoalToast: string;
  livesOpenAgain: string;
}> = {
  en: {
    name: "Mira",
    subtitle: "AI, not an adviser",
    testSubtitle: "AI, test version",
    panelAriaLabel: "Mira panel",
    closeAriaLabel: "Close Mira",
    voiceAriaLabel: "Voice chat",
    newChatAriaLabel: "New conversation",
    lookingAt: "Looking at",
    forWord: " for ",
    greeting: "What would you like to understand, {name}?",
    askAboutPage: "Ask about this page",
    askPlaceholder: "Ask about your money",
    followUpPlaceholder: "Ask a follow-up",
    askAriaLabel: "Ask Mira",
    sendAriaLabel: "Send",
    stopAriaLabel: "Stop",
    quickModeNotice: "**Mira is in quick mode.** Answers are the same, but please keep questions simple for a few minutes.",
    notEnabledToast: "Mira is coming soon. Your portfolio assistant will be here to help.",
    consentNeededText: "I need your permission to read this. You can give it in Data & Privacy.",
    consentNeededLink: "Open Data & privacy",
    streamFailedText: "I couldn't finish that. Please try again.",
    tryAgain: "Try again",
    scopeResetNotice: "Now looking at {who}. This is a new conversation.",
    receiptTitle: "How this was worked out",
    receiptNotIncluded: "Not included",
    receiptNewerData: "Newer data is available",
    receiptSavePdf: "Save as PDF",
    receiptClose: "Close",
    feedbackPrompt: "Was this helpful?",
    feedbackYes: "Yes",
    feedbackNo: "No",
    feedbackThanks: "Thanks for the feedback.",
    feedbackReasons: ["Wrong numbers", "Did not answer my question", "Too long", "Something else"],
    defaultSuggestions: [
      "Why did my total change this month?",
      "How is our money split?",
      "Which fund moved the most today?",
    ],
    pageSuggestions: {
      tax: ["How much tax would I pay this year?", "Which gains turn long term soon?", "How much of my tax-free limit is left?"],
      overlap: ["Which of our funds hold the same stocks?", "Which stock do we own the most of?", "How is our money split?"],
      vault: ["Which documents are missing?", "Which folios have no nominee?", "Where is my latest statement?"],
      planning: ["What if the market falls like in 2020?", "How much do our SIPs add each month?", "How is our money split?"],
      "mutual-funds": ["Which fund grew the most?", "Which SIPs are running?", "What do our funds cost us in a year?"],
    },
    wholeFamily: "the whole family",
    weekTitle: "Your week",
    undo: "Undo",
    loading: "Loading…",
    receiptFailed: "I couldn't finish that. Please try again.",
    copyFailed: "I could not copy it. Select the text and copy it yourself.",
    memoryChangeLabel: "What should I remember?",
    memorySave: "Save",
    undone: "Undone.",
    bothRightNoted: "Noted — you are both right.",
    draftTitle: "Draft to copy",
    copyDraft: "Copy",
    copiedDraft: "Copied",
    draftNote: "Mira sends nothing. Paste this if you want to send it yourself.",
    briefingTitle: "While you were away",
    closePopupAriaLabel: "Close the pop-up",
    notUsefulToast: "Noted. Less like this.",
    memoryConfirmedToast: "Got it. Saved.",
    memoryForgottenToast: "Forgotten.",
    memoryUpdatedToast: "Updated.",
    suggestionNotedToast: "Noted.",
    openItAgain: "Open it again",
    livesScenarioAriaLabel: "Choose a scenario",
    livesCollege: "College",
    livesHouse: "House",
    livesCar: "Car",
    livesRetire: "Retirement",
    livesAll: "All together",
    livesNew: "+ Your own",
    livesSavingEachMonth: "Saving each month",
    livesTryThat: "Try that",
    livesPickDot: "Every dot has its own story. Pick one, or start here.",
    livesSparkAriaLabel: "How the money went in this life",
    livesUnlucky: "An unlucky life",
    livesMiddling: "A middling life",
    livesLucky: "A lucky life",
    livesCostToday: "Cost today",
    livesWhen: "When",
    livesCostByThen: "Cost by then, prices up 6% a year",
    livesYesShowMe: "Yes, show me",
    livesStartAgain: "Start again",
    livesInputPlaceholder: "Type your own goal, cost and year",
    livesOwnExamples: [
      "Take my parents to Europe in 2029, around 8 lakh",
      "My sister’s wedding in 3 years, 15 lakh",
      "Start a bakery, 12 lakh",
    ],
    livesNotEnoughHistoryTitle: "Not enough history yet",
    livesNotEnoughHistoryBody: "1,000 lives needs at least a year of investment history.",
    livesCanvasAria: "1,000 dots, one for each possible future. {reached} are green, which means the plan works. Totals are written below.",
    livesOwnAddedToast: "Added. It is in “All together” too.",
    livesKeepOneGoalToast: "Keep at least one goal ticked.",
    livesOpenAgain: "Open it again",
  },
  hi: {
    name: "Mira",
    subtitle: "AI है, सलाहकार नहीं",
    testSubtitle: "AI, परीक्षण संस्करण",
    panelAriaLabel: "Mira पैनल",
    closeAriaLabel: "Mira बंद कीजिए",
    voiceAriaLabel: "बोलकर बात कीजिए",
    newChatAriaLabel: "नई बातचीत",
    lookingAt: "अभी खुला है:",
    forWord: ", ",
    greeting: "{name}, आप क्या समझना चाहेंगे?",
    askAboutPage: "इस पेज के बारे में पूछिए",
    askPlaceholder: "अपने पैसे के बारे में पूछिए",
    followUpPlaceholder: "आगे पूछिए",
    askAriaLabel: "Mira से पूछिए",
    sendAriaLabel: "भेजिए",
    stopAriaLabel: "रोकिए",
    quickModeNotice: "**अभी छोटे जवाब मिलेंगे।** आँकड़े वही हैं। कुछ मिनट तक सवाल आसान रखिए।",
    notEnabledToast: "Mira जल्द आ रही है। आपकी पोर्टफोलियो सहायक यहीं मिलेगी।",
    consentNeededText: "इसे पढ़ने के लिए मुझे आपकी अनुमति चाहिए। आप इसे डेटा और प्राइवेसी में दे सकते हैं।",
    consentNeededLink: "डेटा और प्राइवेसी खोलिए",
    streamFailedText: "यह पूरा नहीं हो सका। कृपया फिर कोशिश कीजिए।",
    tryAgain: "फिर कोशिश कीजिए",
    scopeResetNotice: "अब {who} का हिसाब दिख रहा है। यह नई बातचीत है।",
    receiptTitle: "यह हिसाब कैसे लगा",
    receiptNotIncluded: "शामिल नहीं",
    receiptNewerData: "नए आँकड़े आ गए हैं",
    receiptSavePdf: "PDF सेव कीजिए",
    receiptClose: "बंद कीजिए",
    feedbackPrompt: "क्या यह काम आया?",
    feedbackYes: "हाँ",
    feedbackNo: "नहीं",
    feedbackThanks: "बताने के लिए धन्यवाद।",
    feedbackReasons: ["आँकड़े ग़लत हैं", "मेरे सवाल का जवाब नहीं मिला", "जवाब बहुत लंबा है", "कुछ और"],
    defaultSuggestions: ["इस महीने मेरा कुल क्यों बदला?", "हमारा पैसा कहाँ-कहाँ लगा है?", "आज सबसे ज़्यादा कौन सा फंड बदला?"],
    pageSuggestions: {
      tax: ["इस साल मेरा कितना टैक्स बनेगा?", "कौन सा मुनाफ़ा जल्द लॉन्ग टर्म होगा?", "मेरी टैक्स-फ़्री सीमा कितनी बची है?"],
      overlap: ["हमारे किन फंड में एक जैसे शेयर हैं?", "हमारे पास सबसे ज़्यादा कौन सा शेयर है?", "हमारा पैसा कहाँ-कहाँ लगा है?"],
      vault: ["कौन से काग़ज़ कम हैं?", "किन फोलियो में नॉमिनी नहीं है?", "मेरा नया स्टेटमेंट कहाँ है?"],
      planning: ["बाज़ार 2020 की तरह गिरे तो क्या होगा?", "हमारी SIP हर महीने कितना जोड़ती हैं?", "हमारा पैसा कहाँ-कहाँ लगा है?"],
      "mutual-funds": ["कौन सा फंड सबसे ज़्यादा बढ़ा?", "कौन सी SIP चल रही हैं?", "हमारे फंड का साल का ख़र्च कितना है?"],
    },
    wholeFamily: "पूरे परिवार",
    weekTitle: "आपका हफ़्ता",
    undo: "वापस लीजिए",
    loading: "खुल रहा है…",
    receiptFailed: "यह पूरा नहीं हो सका। कृपया फिर कोशिश कीजिए।",
    copyFailed: "कॉपी नहीं हो सका। टेक्स्ट चुनकर ख़ुद कॉपी कीजिए।",
    memoryChangeLabel: "मुझे क्या याद रखना चाहिए?",
    memorySave: "सेव कीजिए",
    undone: "वापस ले लिया।",
    bothRightNoted: "नोट कर लिया — आप दोनों सही हैं।",
    draftTitle: "कॉपी करने के लिए ड्राफ़्ट",
    copyDraft: "कॉपी कीजिए",
    copiedDraft: "कॉपी हो गया",
    draftNote: "Mira कुछ नहीं भेजती। चाहें तो इसे ख़ुद भेजें।",
    briefingTitle: "जब आप नहीं थे",
    closePopupAriaLabel: "पॉप-अप बंद कीजिए",
    notUsefulToast: "समझ गई। ऐसा कम दिखाऊँगी।",
    memoryConfirmedToast: "समझ गई। याद रखूँगी।",
    memoryForgottenToast: "भुला दिया गया।",
    memoryUpdatedToast: "बदल दिया गया।",
    suggestionNotedToast: "नोट कर लिया।",
    openItAgain: "फिर से खोलिए",
    livesScenarioAriaLabel: "कोई लक्ष्य चुनिए",
    livesCollege: "कॉलेज",
    livesHouse: "घर",
    livesCar: "कार",
    livesRetire: "रिटायरमेंट",
    livesAll: "सब एक साथ",
    livesNew: "+ अपना लक्ष्य",
    livesSavingEachMonth: "हर महीने बचत",
    livesTryThat: "इसे आज़माइए",
    livesPickDot: "हर बिंदु की अपनी कहानी है। कोई एक चुनिए, या यहाँ से शुरू कीजिए।",
    livesSparkAriaLabel: "इस जीवन में पैसा कैसे चला",
    livesUnlucky: "मुश्किल जीवन",
    livesMiddling: "औसत जीवन",
    livesLucky: "अच्छा जीवन",
    livesCostToday: "आज की लागत",
    livesWhen: "कब",
    livesCostByThen: "तब तक की लागत, 6% सालाना महंगाई से",
    livesYesShowMe: "हाँ, दिखाइए",
    livesStartAgain: "फिर से शुरू कीजिए",
    livesInputPlaceholder: "अपना लक्ष्य, लागत और साल लिखिए",
    livesOwnExamples: [
      "2029 में माता-पिता को यूरोप ले जाना, लगभग 8 लाख",
      "बहन की शादी 3 साल में, 15 लाख",
      "बेकरी शुरू करना, 12 लाख",
    ],
    livesNotEnoughHistoryTitle: "अभी पर्याप्त इतिहास नहीं है",
    livesNotEnoughHistoryBody: "1,000 जीवन देखने के लिए कम से कम एक साल का निवेश इतिहास चाहिए।",
    livesCanvasAria: "1,000 बिंदु, हर संभावित भविष्य के लिए एक। {reached} हरे हैं, यानी योजना काम करती है। कुल नीचे लिखे हैं।",
    livesOwnAddedToast: "जोड़ दिया गया। यह “सब एक साथ” में भी है।",
    livesKeepOneGoalToast: "कम से कम एक लक्ष्य चुना रहने दीजिए।",
    livesOpenAgain: "फिर से खोलिए",
  },
};

export const CHAR_LIMIT = 500;
export const CHAR_COUNT_FROM = 450;
