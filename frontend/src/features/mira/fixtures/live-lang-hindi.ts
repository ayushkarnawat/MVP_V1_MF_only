import type { GalleryCase } from "../uiTypes";

export const liveLangHindi: GalleryCase = {
  name: "live-lang-hindi",
  page: "home",
  chips: [],
  turns: [],
  placeholder: "अपने पैसे के बारे में पूछिए",
  liveLang: {
    lang: "hi",
    lookingAt: "होम, पूरा परिवार",
    question: "मेरा पैसा क्यों बढ़ा?",
    lead: "30 नवंबर से आपके परिवार की कुल रकम ₹84,000 बढ़ी है।",
    rows: [
      { label: "नया पैसा", value: "₹33,000" },
      { label: "बाज़ार से", value: "₹51,000" },
      { label: "आज कुल", value: "₹47,55,900" },
    ],
    check: "✓ 4 आँकड़े जाँचे गए",
    buttons: [
      "मेरा पैसा क्यों बढ़ा?",
      "इस महीने क्या-क्या जाएगा?",
      "₹2,00,000 निकालने पर कितना टैक्स?",
    ],
  },
};
