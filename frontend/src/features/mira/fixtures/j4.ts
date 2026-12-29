import type { GalleryCase } from "../uiTypes";

export const j4: GalleryCase = {
  name: "j4",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "Type, or hold to talk",
  turns: [
    {
      id: "j4-t1",
      thread_id: "j4-th",
      language: "hi",
      question: "Kal Mummy ke liye 10 gram gold coin liya, 1.42 lakh mein",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        { type: "sentence", text: "मैंने यह समझा। ग़लत हो तो टैप करके बदलिए।", plain: "मैंने यह समझा। ग़लत हो तो टैप करके बदलिए।" },
        {
          type: "rows",
          style: "fields",
          plain: "Fields",
          rows: [
            { label: "किसके लिए", value: "Meera" },
            { label: "क्या", value: "सोने का सिक्का" },
            { label: "वज़न", value: "10 g" },
            { label: "शुद्धता", value: "24k?", warn: true },
            { label: "कब", value: "27 दिसंबर 2026" },
            { label: "दाम", value: "₹1,42,000" },
          ],
        },
        {
          type: "missing",
          title: "एक बात पक्की कीजिए",
          text: "आपने शुद्धता नहीं बताई। 24k रखूँ?",
          plain: "एक बात पक्की कीजिए आपने शुद्धता नहीं बताई। 24k रखूँ?",
        },
        {
          type: "next",
          style: "foot",
          plain: "हाँ, जोड़िए 22k है बिल की फ़ोटो दीजिए",
          items: [
            { label: "हाँ, जोड़िए", primary: true, do: { kind: "job", id: "j4", act: "confirm" } },
            { label: "22k है", do: { kind: "ask", text: "22k है" } },
            { label: "बिल की फ़ोटो दीजिए", do: { kind: "ask", text: "बिल की फ़ोटो दीजिए" } },
          ],
        },
      ],
    },
  ],
};
