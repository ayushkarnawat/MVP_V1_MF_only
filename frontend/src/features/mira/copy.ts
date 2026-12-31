import type { Lang } from "./types";

export const MIRA_COPY: Record<Lang, {
  name: string;
  subtitle: string;
  testSubtitle: string;
  panelAriaLabel: string;
  closeAriaLabel: string;
  voiceAriaLabel: string;
  newChatAriaLabel: string;
  newChat: string; // new words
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
  livesNew: string;
  livesSavingEachMonth: string;
  livesTryThat: string;
  livesPickDot: string;
  livesSparkAriaLabel: string;
  livesUnlucky: string;
  livesMiddling: string;
  livesLucky: string;
  livesYesShowMe: string;
  livesStartAgain: string;
  livesInputPlaceholder: string;
  livesCanvasAria: string;
  livesOwnAddedToast: string;
  livesKeepOneGoalToast: string;
  livesOpenAgain: string;
  livesYears: string;
  livesYourGoals: string;
  livesSooner: string;
  livesLater: string;
  livesOwnQuestion: string;
  livesOwnSub: string;
  livesOwnCheck: string;
  livesRetry: string;
  circleToAsk: string;
  circleOutside: string;
  circleWhichLine: string;
  pointerMissingCard: string;
  circleAsked: string;
  circleMoveEnds: string;
  circleFrom: string;
  circleTo: string;
  circleOneForMe: string;
  pointerGo: string;
  pointerPressItYourself: string;
  dropAnywhereHint: string;
  maxFilesError: string;
  changedPreviewNotice: string;
  nothingSavedYet: string;
  passwordLabel: string;
  passwordPlaceholder: string;
  passwordSubmit: string;
  yesSave: string;
  cancel: string;
  undoEverything: string;
  giveAllToMira: string;
  emptyTheDrawer: string;
  whatYouDropped: string;
  activityTitle: string;
  activitySub: string;
  activityFoot: string;
  activityLook: string;
  activityToday: string;
  activityYesterday: string;
  activityEarlier: string;
  drawerEmpty: string;
  saved: string;
  allPapersSorted: string;
  readingPaper: string;
  stillInPile: string;
  readOnDevice: string;
  cannotReadOnDevice: string;
  sendPictureToServer: string;
  maskingNotice: string;
  previousMonth: string;
  nextMonth: string;
  noPaymentsMonth: string;
  confirmCell: string;
  addPicture: string;
  editFieldSave: string;
  pitchTitle: string;
  pitchSubtitle: string;
  pitchToldHeading: string;
  pitchTextareaAria: string;
  pitchCheckButton: string;
  pitchSavePromise: string;
  pitchSavedToast: string;
  promiseBookTitle: string;
  promiseBookSubtitle: string;
  promiseCount: string;
  promiseOne: string;
  promiseEmpty: string;
  promiseDiffers: string;
  promiseMatches: string;
  promiseWaiting: string;
  promiseToldLabel: string;
  promisePaperPageLabel: string;
  promisePaperLabel: string;
  promiseDaysLeft: string;
  promiseReturnNote: string;
  promiseDraftBtn: string;
  promiseOpenPageBtn: string;
  promiseDropTitle: string;
  promiseDropSub: string;
  promisePasteBtn: string;
  promiseAddFileBtn: string;
  promiseSayItBtn: string;
  promiseDraftTitle: string;
  promiseDraftSubject: string;
  promiseDraftTold: string;
  promiseDraftFound: string;
  promiseDraftFoundPage: string;
  promiseDraftClosing: string;
  languageLabel: string;
  languageEnglish: string;
  languageHindi: string;
  talkAriaLabel: string;
  talkRecordingAriaLabel: string;
  talkPlaceholder: string;
  micDeniedText: string;
  heardHint: string;
  readAloud: string;
  stopSpeaking: string;
  voiceChatBanner: string;
  voiceChatListening: string;
  voiceChatDeletedNote: string;
  endVoiceChat: string;
  voiceChatInputPlaceholder: string;
  voiceFailed: string;
  maxFileSizeError: string;
  binPortfolio: string;
  binVault: string;
  binGoldProperty: string;
  binOneQuestion: string;
  binLeftOut: string;
  papersSavedInPlaces: string;
  jobExpiredText: string;
  orderCheckAboutToDo: string;
  orderCheckDefaultHeading: string;
  monthWhat: string;
  monthAmount: string;
  monthDayOfMonth: string;
  monthFrequency: string;
  monthFrequencyMonthly: string;
  monthFrequencyAnnual: string;
  monthFrequencyOnce: string;
  monthWeekdays: readonly string[];
  pageHome: string;
  pageOverview: string;
  pageTax: string;
  pageWhatIf: string;
  pageOverlap: string;
  pageVault: string;
  pagePlanning: string;
  consentGreeting: string;
  consentIntro: string;
  miraMayRead: string;
  yourPortfolio: string;
  consentPortfolioSub: string;
  consentNeededBadge: string;
  yourJournal: string;
  consentJournalSub: string;
  yourVault: string;
  consentVaultSub: string;
  consentChk1: string;
  consentChk2: string;
  consentChk3: string;
  consentAgree: string;
  consentNotNow: string;
  consentReadNotice: string;
  consentVoicePicNote: string;
  consentAgreeOne: string;
  yesDelete: string;
  deleteSure: string;
  readingFiles: string;
  phoneOnlyWebsite: string;
  promiseDayLeft: string;
  promiseLastDay: string;
  promiseDeleteSure: string;
  settingsIntro: string;
  settingsPortfolioAgreed: string;
  settingsPortfolioAgreedPlain: string;
  settingsPortfolioNotAgreed: string;
  settingsJournalSub: string;
  settingsVaultSub: string;
  settingsAdultsSub: string;
  settingsChildrenLabel: string;
  settingsChildrenSub: string;
  settingsBlocked: string;
  miraMayRemember: string;
  saveMyChats: string;
  saveMyChatsSub: string;
  rememberFacts: string;
  rememberFactsSub: string;
  memoryEdit: string;
  memoryDelete: string;
  deleteEverything: string;
  stopUsingMira: string;
  stopConfirmTitle: string;
  stopConfirmBody: string;
  stopConfirmButton: string;
  deleteAllConfirmTitle: string;
  deleteAllConfirmBody: string;
  savedChatsTitle: string;
  keepThemFor: string;
  days30: string;
  days90: string;
  year1: string;
  savedChatsOffNote: string;
  deleteAllChats: string;
  noSavedChats: string;
  remindersTitle: string;
}> = {
  en: {
    name: "Mira",
    subtitle: "AI, not an adviser",
    testSubtitle: "AI, test version",
    panelAriaLabel: "Mira panel",
    closeAriaLabel: "Close Mira",
    voiceAriaLabel: "Voice chat",
    newChatAriaLabel: "New conversation",
    newChat: "New chat", // new words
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
    livesNew: "+ Your own",
    livesSavingEachMonth: "Saving each month",
    livesTryThat: "Try that",
    livesPickDot: "Every dot has its own story. Pick one, or start here.",
    livesSparkAriaLabel: "How the money went in this life",
    livesUnlucky: "An unlucky life",
    livesMiddling: "A middling life",
    livesLucky: "A lucky life",
    livesYesShowMe: "Yes, show me",
    livesStartAgain: "Start again",
    livesInputPlaceholder: "Type your own goal, cost and year",
    livesCanvasAria: "1,000 dots, one for each possible future. {reached} are green, which means the plan works. Totals are written below.",
    livesOwnAddedToast: "Added. It is in “All together” too.",
    livesKeepOneGoalToast: "Keep at least one goal ticked.",
    livesYears: "{n} years",
    livesYourGoals: "your goals",
    livesSooner: "{goal}: one year sooner",
    livesLater: "{goal}: one year later",
    livesOwnQuestion: "What are you saving for?",
    livesOwnSub: "Say it in your own words, with a rough cost and when.",
    livesOwnCheck: "Did I get this right?",
    livesRetry: "Try again",
    livesOpenAgain: "Open it again",
    circleToAsk: "Circle to ask",
    circleOutside: "That circle was outside the lines. Try circling a line, or use the sliders.",
    circleWhichLine: "Two lines are close here. Which one did you mean?",
    pointerMissingCard: "I could not find that section on this page. Look in the main cards or tabs above.",
    circleAsked: "What happened here?",
    circleMoveEnds: "Not what you meant? Move either end.",
    circleFrom: "From",
    circleTo: "To",
    circleOneForMe: "Circle one for me",
    pointerGo: "Go",
    pointerPressItYourself: "Please press that button yourself.",
    dropAnywhereHint: "Drop anywhere for Mira",
    maxFilesError: "20 files at most.",
    changedPreviewNotice: "Something changed since. Please look again.",
    nothingSavedYet: "Nothing is saved until you say yes",
    passwordLabel: "Password",
    passwordPlaceholder: "Type the file password",
    passwordSubmit: "Open file",
    yesSave: "Yes",
    cancel: "Cancel",
    undoEverything: "Undo everything",
    giveAllToMira: "Give it all to Mira",
    emptyTheDrawer: "Empty the drawer",
    whatYouDropped: "What you dropped",
    activityTitle: "Activity",
    activitySub: "Everything Mira did for you",
    activityFoot: "Mira never deletes, pays or sends anything.",
    activityLook: "Look",
    activityToday: "Today",
    activityYesterday: "Yesterday",
    activityEarlier: "Earlier",
    drawerEmpty: "Drawer empty",
    saved: "Saved",
    allPapersSorted: "All {n} papers have been sorted. Undo puts them back here.",
    readingPaper: "Reading paper {i} of {n}: {name}",
    stillInPile: "{n} papers, still in a pile.",
    readOnDevice: "Read on this device",
    cannotReadOnDevice: "I cannot read pictures on this device. Send this picture to the server to read it?",
    sendPictureToServer: "Send picture",
    maskingNotice: "Card, PAN and account numbers are hidden before anything leaves.",
    previousMonth: "Previous month",
    nextMonth: "Next month",
    noPaymentsMonth: "No payments in this month.",
    confirmCell: "Confirm",
    addPicture: "Add a picture",
    editFieldSave: "Save",
    pitchTitle: "Pitch Check",
    pitchSubtitle: "Facts and questions, not a verdict",
    pitchToldHeading: "What you were told",
    pitchTextareaAria: "The pitch",
    pitchCheckButton: "Check this pitch",
    pitchSavePromise: "Save to Promise Book",
    pitchSavedToast: "Saved to Promise Book.",
    promiseBookTitle: "Promise Book",
    promiseBookSubtitle: "What your family was told, and what the papers say.",
    promiseCount: "{n} promises",
    promiseOne: "1 promise",
    promiseEmpty: "No promises saved yet.",
    promiseDiffers: "Differs",
    promiseMatches: "Matches",
    promiseWaiting: "Not bought",
    promiseToldLabel: "What you were told",
    promisePaperPageLabel: "What the policy says, page {page}",
    promisePaperLabel: "What the papers say",
    promiseDaysLeft: "{n} days left",
    promiseReturnNote: "Ends {date}.",
    promiseDraftBtn: "Draft a message to the insurer",
    promiseOpenPageBtn: "Open page {page}",
    promiseDropTitle: "Is someone selling you something now?",
    promiseDropSub: "Paste the message, add a photo or PDF, or say what they told you.",
    promisePasteBtn: "Paste a message",
    promiseAddFileBtn: "Add a photo or PDF",
    promiseSayItBtn: "Say it",
    promiseDraftTitle: "Message to the insurer",
    promiseDraftSubject: "Subject: Clarification on {about}",
    promiseDraftTold: "I was told: “{promised}”.",
    promiseDraftFound: "The document states: “{found}”.",
    promiseDraftFoundPage: "The document (page {page}) states: “{found}”.",
    promiseDraftClosing: "Please clarify in writing which terms apply.",
    languageLabel: "Language",
    languageEnglish: "English",
    languageHindi: "हिन्दी",
    talkAriaLabel: "Hold to talk",
    talkRecordingAriaLabel: "Recording. Release or tap to stop",
    talkPlaceholder: "Type, or hold to talk",
    micDeniedText: "Microphone access is off. Type your question below instead.",
    heardHint: "What I heard. Tap a word to fix it.",
    readAloud: "Read aloud",
    stopSpeaking: "Stop speaking",
    voiceChatBanner: "Voice is on. Mira speaks its answers.",
    voiceChatListening: "Listening. Ask the next question when you are ready.",
    voiceChatDeletedNote: "Your voice is deleted as soon as it is written down.",
    endVoiceChat: "End voice chat",
    voiceChatInputPlaceholder: "Or type here",
    voiceFailed: "I could not hear that clearly. Please try again or type.",
    maxFileSizeError: "A file can be at most 20 MB.",
    binPortfolio: "Portfolio",
    binVault: "Vault",
    binGoldProperty: "Gold and property",
    binOneQuestion: "One question",
    binLeftOut: "Left out",
    papersSavedInPlaces: "{n} papers saved in their places.",
    jobExpiredText: "This preview expired. Please add the files again.",
    orderCheckAboutToDo: "What you are about to do",
    orderCheckDefaultHeading: "Order",
    monthWhat: "What",
    monthAmount: "Amount",
    monthDayOfMonth: "Day of month",
    monthFrequency: "How often",
    monthFrequencyMonthly: "Every month",
    monthFrequencyAnnual: "Once a year",
    monthFrequencyOnce: "Only once",
    monthWeekdays: ["M", "T", "W", "T", "F", "S", "S"],
    pageHome: "Home",
    pageOverview: "Overview",
    pageTax: "Tax & Gains",
    pageWhatIf: "What-If",
    pageOverlap: "Overlap",
    pageVault: "Vault",
    pagePlanning: "Planning",
    consentGreeting: "Before we start, {name}",
    consentIntro: "Mira answers questions about your money, using what is already in Unifolio. It runs on Unifolio’s own server. Nothing goes to another AI company.",
    miraMayRead: "Mira may read",
    yourPortfolio: "Your portfolio",
    consentPortfolioSub: "And the family members you can already see",
    consentNeededBadge: "Needed",
    yourJournal: "Your Journal notes",
    consentJournalSub: "Quoted, never changed",
    yourVault: "Your Vault documents",
    consentVaultSub: "Read only to answer you",
    consentChk1: "Mira changes nothing without your yes.",
    consentChk2: "Mira never buys, sells or moves money.",
    consentChk3: "You can stop at any time in Data & Privacy.",
    consentAgree: "Agree and start",
    consentNotNow: "Not now",
    consentReadNotice: "Read the full notice",
    consentVoicePicNote: "Voice and pictures are asked for separately, the first time you use them.",
    consentAgreeOne: "Agree",
    yesDelete: "Yes, delete",
    deleteSure: "Delete this?",
    readingFiles: "Reading your files…",
    phoneOnlyWebsite: "This page is on the Unifolio website. The phone app does not have it yet.",
    promiseDayLeft: "1 day left",
    promiseLastDay: "Today is the last day",
    promiseDeleteSure: "Delete this promise?",
    settingsIntro: "What Mira may read and remember. Mira runs on Unifolio’s own server.",
    settingsPortfolioAgreed: "Agreed {date}",
    settingsPortfolioAgreedPlain: "Agreed",
    settingsPortfolioNotAgreed: "Off until you turn it on",
    settingsJournalSub: "Quoted, never changed",
    settingsVaultSub: "Off until you turn it on",
    settingsAdultsSub: "Adults you can already see",
    settingsChildrenLabel: "Children",
    settingsChildrenSub: "Not available yet",
    settingsBlocked: "Blocked",
    miraMayRemember: "Mira may remember",
    saveMyChats: "Save my chats",
    saveMyChatsSub: "Off unless you turn it on",
    rememberFacts: "Remember facts I confirm",
    rememberFactsSub: "Mira asks before saving one",
    memoryEdit: "Edit",
    memoryDelete: "Delete",
    deleteEverything: "Delete everything Mira remembers",
    stopUsingMira: "Stop using Mira",
    stopConfirmTitle: "Stop using Mira?",
    stopConfirmBody: "This deletes your chats, memories, briefings and unfinished jobs. Anything you already said yes to stays in your account, with its record.",
    stopConfirmButton: "Stop and delete",
    deleteAllConfirmTitle: "Delete everything Mira remembers?",
    deleteAllConfirmBody: "This deletes all your chats and the facts Mira remembers. Reminders stay.",
    savedChatsTitle: "Saved chats",
    keepThemFor: "Keep them for",
    days30: "30 days",
    days90: "90 days",
    year1: "1 year",
    savedChatsOffNote: "Turning this off deletes all saved chats.",
    deleteAllChats: "Delete all chats",
    noSavedChats: "No saved chats.",
    remindersTitle: "Watches and reminders",
  },
  hi: {
    name: "Mira",
    subtitle: "AI, सलाहकार नहीं",
    testSubtitle: "AI, परीक्षण संस्करण",
    panelAriaLabel: "Mira पैनल",
    closeAriaLabel: "Mira बंद कीजिए",
    voiceAriaLabel: "बोलकर बात कीजिए",
    newChatAriaLabel: "नई बातचीत",
    newChat: "नई बातचीत", // new words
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
    livesNew: "+ अपना लक्ष्य",
    livesSavingEachMonth: "हर महीने बचत",
    livesTryThat: "इसे आज़माइए",
    livesPickDot: "हर बिंदु की अपनी कहानी है। कोई एक चुनिए, या यहाँ से शुरू कीजिए।",
    livesSparkAriaLabel: "इस जीवन में पैसा कैसे चला",
    livesUnlucky: "मुश्किल जीवन",
    livesMiddling: "औसत जीवन",
    livesLucky: "अच्छा जीवन",
    livesYesShowMe: "हाँ, दिखाइए",
    livesStartAgain: "फिर से शुरू कीजिए",
    livesInputPlaceholder: "अपना लक्ष्य, लागत और साल लिखिए",
    livesCanvasAria: "1,000 बिंदु, हर संभावित भविष्य के लिए एक। {reached} हरे हैं, यानी योजना काम करती है। कुल नीचे लिखे हैं।",
    livesOwnAddedToast: "जोड़ दिया गया। यह “सब एक साथ” में भी है।",
    livesKeepOneGoalToast: "कम से कम एक लक्ष्य चुना रहने दीजिए।",
    livesYears: "{n} साल",
    livesYourGoals: "आपके लक्ष्य",
    livesSooner: "{goal}: एक साल पहले",
    livesLater: "{goal}: एक साल बाद",
    livesOwnQuestion: "आप किसके लिए बचत कर रहे हैं?",
    livesOwnSub: "अपने शब्दों में बताइए, अंदाज़न ख़र्च और समय के साथ।",
    livesOwnCheck: "क्या मैंने ठीक समझा?",
    livesRetry: "फिर कोशिश कीजिए",
    livesOpenAgain: "फिर से खोलिए",
    circleToAsk: "घेरा बनाकर पूछिए",
    circleOutside: "यह घेरा लाइनों से बाहर था। किसी लाइन पर घेरा बनाइए, या स्लाइडर चलाइए।",
    circleWhichLine: "यहाँ दो लाइनें पास हैं। आप किसके बारे में पूछ रहे हैं?",
    pointerMissingCard: "यह हिस्सा अभी इस पेज पर नहीं दिखा। ऊपर दिए कार्ड या टैब में देखिए।",
    circleAsked: "यहाँ क्या हुआ?",
    circleMoveEnds: "यह नहीं पूछना था? कोई भी सिरा खिसकाइए।",
    circleFrom: "कब से",
    circleTo: "कब तक",
    circleOneForMe: "मेरे लिए एक घेरा बनाइए",
    pointerGo: "चलो",
    pointerPressItYourself: "कृपया यह बटन खुद दबाइए।",
    dropAnywhereHint: "Mira के लिए कहीं भी छोड़िए",
    maxFilesError: "एक बार में ज़्यादा से ज़्यादा 20 फ़ाइलें।",
    changedPreviewNotice: "तब से कुछ बदला है। कृपया फिर से देखिए।",
    nothingSavedYet: "जब तक आप हाँ नहीं कहते, कुछ सेव नहीं होता",
    passwordLabel: "पासवर्ड",
    passwordPlaceholder: "फ़ाइल का पासवर्ड लिखिए",
    passwordSubmit: "फ़ाइल खोलिए",
    yesSave: "हाँ",
    cancel: "रद्द कीजिए",
    undoEverything: "सब वापस लीजिए",
    giveAllToMira: "सब Mira को दीजिए",
    emptyTheDrawer: "दराज खाली कीजिए",
    whatYouDropped: "आपने क्या डाला",
    activityTitle: "गतिविधि",
    activitySub: "Mira ने आपके लिए जो कुछ किया",
    activityFoot: "Mira कभी कुछ डिलीट नहीं करती, पैसे नहीं देती और कुछ नहीं भेजती।",
    activityLook: "देखिए",
    activityToday: "आज",
    activityYesterday: "कल",
    activityEarlier: "पहले",
    drawerEmpty: "दराज खाली",
    saved: "सेव हो गया",
    allPapersSorted: "सभी {n} काग़ज़ अलग-अलग कर दिए गए। वापस लेने पर वे फिर यहाँ आ जाएँगे।",
    readingPaper: "{n} में से {i}वाँ काग़ज़ पढ़ रही हूँ: {name}",
    stillInPile: "{n} काग़ज़, अभी एक ढेर में हैं।",
    readOnDevice: "इसी डिवाइस पर पढ़ा गया",
    cannotReadOnDevice: "मैं इस डिवाइस पर तस्वीर नहीं पढ़ पा रही। क्या इसे पढ़ने के लिए सर्वर पर भेजें?",
    sendPictureToServer: "तस्वीर भेजिए",
    maskingNotice: "कुछ भी बाहर जाने से पहले कार्ड, PAN और खाता नंबर छिपा दिए जाते हैं।",
    previousMonth: "पिछला महीना",
    nextMonth: "अगला महीना",
    noPaymentsMonth: "इस महीने कोई भुगतान नहीं है।",
    confirmCell: "पक्का कीजिए",
    addPicture: "तस्वीर डालिए",
    editFieldSave: "सेव कीजिए",
    pitchTitle: "पिच जाँच",
    pitchSubtitle: "तथ्य और सवाल, कोई फ़ैसला नहीं",
    pitchToldHeading: "आपसे क्या कहा गया",
    pitchTextareaAria: "पिच",
    pitchCheckButton: "इस पिच को जाँचिए",
    pitchSavePromise: "वादा पुस्तिका में सहेजिए",
    pitchSavedToast: "वादा पुस्तिका में सहेज दिया गया।",
    promiseBookTitle: "वादा पुस्तिका",
    promiseBookSubtitle: "आपके परिवार से क्या कहा गया, और काग़ज़ क्या कहते हैं।",
    promiseCount: "{n} वादे",
    promiseOne: "1 वादा",
    promiseEmpty: "अभी कोई वादा सहेजा नहीं गया है।",
    promiseDiffers: "अंतर है",
    promiseMatches: "मेल खाता है",
    promiseWaiting: "ख़रीदा नहीं गया",
    promiseToldLabel: "आपसे क्या कहा गया",
    promisePaperPageLabel: "पॉलिसी क्या कहती है, पेज {page}",
    promisePaperLabel: "काग़ज़ क्या कहते हैं",
    promiseDaysLeft: "{n} दिन बाकी",
    promiseReturnNote: "{date} को समाप्त।",
    promiseDraftBtn: "बीमा कंपनी के लिए संदेश लिखिए",
    promiseOpenPageBtn: "पेज {page} खोलिए",
    promiseDropTitle: "क्या अभी कोई आपको कुछ बेच रहा है?",
    promiseDropSub: "संदेश पेस्ट कीजिए, फ़ोटो या PDF जोड़िए, या बताइए कि उन्होंने क्या कहा।",
    promisePasteBtn: "संदेश पेस्ट कीजिए",
    promiseAddFileBtn: "फ़ोटो या PDF जोड़िए",
    promiseSayItBtn: "बोलकर बताइए",
    promiseDraftTitle: "बीमा कंपनी को संदेश",
    promiseDraftSubject: "विषय: {about} के बारे में स्पष्टीकरण",
    promiseDraftTold: "मुझसे कहा गया था: “{promised}”।",
    promiseDraftFound: "काग़ज़ में लिखा है: “{found}”।",
    promiseDraftFoundPage: "काग़ज़ (पेज {page}) में लिखा है: “{found}”।",
    promiseDraftClosing: "कृपया लिखकर बताइए कि कौन सी शर्तें लागू होती हैं।",
    languageLabel: "भाषा",
    languageEnglish: "English",
    languageHindi: "हिन्दी",
    talkAriaLabel: "बोलने के लिए दबाए रखिए",
    talkRecordingAriaLabel: "रिकॉर्ड हो रहा है। रोकने के लिए छोड़िए या दबाइए",
    talkPlaceholder: "लिखिए, या बोलने के लिए दबाए रखिए",
    micDeniedText: "माइक्रोफ़ोन बंद है। नीचे लिखकर पूछिए।",
    heardHint: "मैंने यह सुना। ठीक करने के लिए शब्द दबाइए।",
    readAloud: "सुनाइए",
    stopSpeaking: "बोलना रोकिए",
    voiceChatBanner: "आवाज़ चालू है। Mira बोलकर जवाब देगी।",
    voiceChatListening: "सुन रही हूँ। तैयार हों तो अगला सवाल पूछिए।",
    voiceChatDeletedNote: "आपकी आवाज़ लिखते ही मिटा दी जाती है।",
    endVoiceChat: "आवाज़ वाली बातचीत बंद कीजिए",
    voiceChatInputPlaceholder: "या यहाँ लिखिए",
    voiceFailed: "मैं साफ़ नहीं सुन पाई। कृपया फिर कोशिश कीजिए या लिखिए।",
    maxFileSizeError: "एक फ़ाइल 20 MB तक की हो सकती है।",
    binPortfolio: "पोर्टफ़ोलियो",
    binVault: "वॉल्ट",
    binGoldProperty: "सोना और संपत्ति",
    binOneQuestion: "एक सवाल",
    binLeftOut: "छोड़ा गया",
    papersSavedInPlaces: "{n} काग़ज़ अपनी जगह सेव हो गए।",
    jobExpiredText: "यह प्रीव्यू समाप्त हो गया। कृपया फ़ाइलें फिर से जोड़िए।",
    orderCheckAboutToDo: "आप यह करने जा रहे हैं",
    orderCheckDefaultHeading: "ऑर्डर",
    monthWhat: "क्या",
    monthAmount: "रक़म",
    monthDayOfMonth: "महीने की तारीख़",
    monthFrequency: "कितनी बार",
    monthFrequencyMonthly: "हर महीने",
    monthFrequencyAnnual: "साल में एक बार",
    monthFrequencyOnce: "एक ही बार",
    monthWeekdays: ["सो", "मं", "बु", "गु", "शु", "श", "र"],
    pageHome: "होम",
    pageOverview: "ओवरव्यू",
    pageTax: "टैक्स और मुनाफ़ा",
    pageWhatIf: "क्या हो अगर",
    pageOverlap: "ओवरलैप",
    pageVault: "वॉल्ट",
    pagePlanning: "प्लानिंग",
    consentGreeting: "शुरू करने से पहले, {name}",
    consentIntro: "Mira आपके पैसों से जुड़े सवालों के जवाब देती है, Unifolio में मौजूद जानकारी के आधार पर। यह Unifolio के अपने सर्वर पर चलती है। किसी दूसरी AI कंपनी को कुछ नहीं जाता।",
    miraMayRead: "Mira क्या पढ़ सकती है",
    yourPortfolio: "आपका पोर्टफोलियो",
    consentPortfolioSub: "और परिवार के वे सदस्य जिन्हें आप पहले से देख सकते हैं",
    consentNeededBadge: "ज़रूरी",
    yourJournal: "आपके जर्नल नोट्स",
    consentJournalSub: "सिर्फ़ आपके शब्द दिखाए जाते हैं, बदले नहीं जाते",
    yourVault: "आपके वॉल्ट दस्तावेज़",
    consentVaultSub: "केवल जवाब देने के लिए पढ़े जाते हैं",
    consentChk1: "Mira आपकी हाँ के बिना कुछ नहीं बदलती।",
    consentChk2: "Mira कभी कुछ ख़रीदती या बेचती नहीं, और पैसे नहीं भेजती।",
    consentChk3: "आप इसे डेटा और प्राइवेसी में कभी भी बंद कर सकते हैं।",
    consentAgree: "सहमत हूँ, शुरू कीजिए",
    consentNotNow: "अभी नहीं",
    consentReadNotice: "पूरा नोटिस पढ़िए",
    consentVoicePicNote: "आवाज़ और तस्वीरों की अनुमति पहली बार इस्तेमाल करने पर अलग से माँगी जाती है।",
    consentAgreeOne: "सहमत हूँ",
    yesDelete: "हाँ, हटाइए",
    deleteSure: "क्या इसे हटाना है?",
    readingFiles: "आपकी फ़ाइलें पढ़ रही हूँ…",
    phoneOnlyWebsite: "यह पेज Unifolio की वेबसाइट पर है। फ़ोन ऐप में यह अभी नहीं है।",
    promiseDayLeft: "1 दिन बाकी",
    promiseLastDay: "आज आख़िरी दिन है",
    promiseDeleteSure: "क्या यह वादा हटाना है?",
    settingsIntro: "Mira क्या पढ़ और याद रख सकती है। Mira Unifolio के अपने सर्वर पर चलती है।",
    settingsPortfolioAgreed: "सहमति {date}",
    settingsPortfolioAgreedPlain: "सहमति दी गई",
    settingsPortfolioNotAgreed: "चालू करने तक बंद",
    settingsJournalSub: "सिर्फ़ आपके शब्द दिखाए जाते हैं, बदले नहीं जाते",
    settingsVaultSub: "चालू करने तक बंद",
    settingsAdultsSub: "वयस्क जिन्हें आप पहले से देख सकते हैं",
    settingsChildrenLabel: "बच्चे",
    settingsChildrenSub: "अभी उपलब्ध नहीं",
    settingsBlocked: "बंद",
    miraMayRemember: "Mira क्या याद रख सकती है",
    saveMyChats: "मेरी बातचीत सेव कीजिए",
    saveMyChatsSub: "चालू करने तक बंद",
    rememberFacts: "जिन बातों पर मैं हाँ कहूँ, उन्हें याद रखिए",
    rememberFactsSub: "सेव करने से पहले Mira पूछती है",
    memoryEdit: "बदलिए",
    memoryDelete: "हटाइए",
    deleteEverything: "Mira जो कुछ याद रखती है, सब हटाइए",
    stopUsingMira: "Mira बंद कीजिए",
    stopConfirmTitle: "क्या Mira को बंद करना है?",
    stopConfirmBody: "इससे आपकी चैट, याद रखी बातें, सूचनाएँ और अधूरे काम मिट जाते हैं। जिन पर आप हाँ कह चुके हैं, वे अपने रिकॉर्ड के साथ आपके खाते में रहते हैं।",
    stopConfirmButton: "बंद कीजिए और हटाइए",
    deleteAllConfirmTitle: "क्या वह सब हटाना है जो Mira याद रखती है?",
    deleteAllConfirmBody: "इससे आपकी सारी बातचीत और Mira की याद रखी बातें हट जाती हैं। रिमाइंडर बने रहते हैं।",
    savedChatsTitle: "सेव बातचीत",
    keepThemFor: "इतने दिन रखिए",
    days30: "30 दिन",
    days90: "90 दिन",
    year1: "1 साल",
    savedChatsOffNote: "इसे बंद करने पर सेव की हुई सारी बातचीत हट जाती है।",
    deleteAllChats: "सारी बातचीत हटाइए",
    noSavedChats: "कोई सेव बातचीत नहीं है।",
    remindersTitle: "वॉच और रिमाइंडर",
  },
};

export const CHAR_LIMIT = 500;
export const CHAR_COUNT_FROM = 450;
