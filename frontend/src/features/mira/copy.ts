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
  wholeFamily: string;
  weekTitle: string;
  undo: string;
  loading: string;
  receiptFailed: string;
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
    wholeFamily: "the whole family",
    weekTitle: "Your week",
    undo: "Undo",
    loading: "Loading…",
    receiptFailed: "I couldn't finish that. Please try again.",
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
    wholeFamily: "पूरे परिवार",
    weekTitle: "आपका हफ़्ता",
    undo: "वापस लीजिए",
    loading: "खुल रहा है…",
    receiptFailed: "यह पूरा नहीं हो सका। कृपया फिर कोशिश कीजिए।",
  },
};

export const CHAR_LIMIT = 500;
export const CHAR_COUNT_FROM = 450;
