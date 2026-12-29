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
    forWord: "for",
    greeting: "What would you like to understand, {name}?",
    askAboutPage: "Ask about this page",
    askPlaceholder: "Ask about your money",
    followUpPlaceholder: "Ask a follow-up",
    askAriaLabel: "Ask Mira",
    sendAriaLabel: "Send",
    stopAriaLabel: "Stop",
    quickModeNotice: "**Mira is in quick mode.** Answers are the same, but please keep questions simple for a few minutes.",
    notEnabledToast: "Mira is coming soon. Your portfolio assistant will be here to help.",
    consentNeededText: "Mira needs your permission before it can read your portfolio.",
    consentNeededLink: "Open Data & privacy",
    streamFailedText: "Mira could not finish that answer.",
    tryAgain: "Try again",
    scopeResetNotice: "Started a new conversation for {who}.",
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
  },
  hi: {
    name: "Mira",
    subtitle: "TODO_HI",
    testSubtitle: "TODO_HI",
    panelAriaLabel: "TODO_HI",
    closeAriaLabel: "TODO_HI",
    voiceAriaLabel: "TODO_HI",
    newChatAriaLabel: "TODO_HI",
    lookingAt: "TODO_HI",
    forWord: "TODO_HI",
    greeting: "TODO_HI",
    askAboutPage: "TODO_HI",
    askPlaceholder: "TODO_HI",
    followUpPlaceholder: "TODO_HI",
    askAriaLabel: "TODO_HI",
    sendAriaLabel: "TODO_HI",
    stopAriaLabel: "TODO_HI",
    quickModeNotice: "TODO_HI",
    notEnabledToast: "TODO_HI",
    consentNeededText: "TODO_HI",
    consentNeededLink: "TODO_HI",
    streamFailedText: "TODO_HI",
    tryAgain: "TODO_HI",
    scopeResetNotice: "TODO_HI",
    receiptTitle: "TODO_HI",
    receiptNotIncluded: "TODO_HI",
    receiptNewerData: "TODO_HI",
    receiptSavePdf: "TODO_HI",
    receiptClose: "TODO_HI",
    feedbackPrompt: "TODO_HI",
    feedbackYes: "TODO_HI",
    feedbackNo: "TODO_HI",
    feedbackThanks: "TODO_HI",
    feedbackReasons: ["TODO_HI", "TODO_HI", "TODO_HI", "TODO_HI"],
    defaultSuggestions: ["TODO_HI", "TODO_HI", "TODO_HI"],
  },
};

export const CHAR_LIMIT = 500;
export const CHAR_COUNT_FROM = 450;
