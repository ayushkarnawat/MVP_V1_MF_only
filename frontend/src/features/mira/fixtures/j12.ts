import type { GalleryCase } from "../uiTypes";

export const j12: GalleryCase = {
  name: "j12",
  page: "home",
  language: "hi",
  languageMenuOpen: true,
  chips: [
    { kind: "page", key: "home", label: "होम" },
    { kind: "person", key: "family", label: "पूरा परिवार" },
  ],
  placeholder: "अपने पैसे के बारे में पूछिए",
  turns: [
    {
      id: "t-j12",
      thread_id: "th-j12",
      language: "hi",
      question: "मेरा पैसा क्यों बढ़ा?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "30 नवंबर से आपके परिवार की कुल रकम **₹84,000** बढ़ी है।",
          plain: "30 नवंबर से आपके परिवार की कुल रकम ₹84,000 बढ़ी है।",
        },
        {
          type: "rows",
          style: "lines",
          plain: "नया पैसा ₹33,000, बाज़ार से ₹51,000, आज कुल ₹47,55,900",
          rows: [
            { label: "नया पैसा", value: "₹33,000" },
            { label: "बाज़ार से", value: "₹51,000" },
            { label: "आज कुल", value: "₹47,55,900", total: true },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "4 आँकड़े जाँचे गए",
          plain: "4 आँकड़े जाँचे गए",
          items: [],
        },
        {
          type: "next",
          style: "pills",
          plain: "हिसाब दिखाइए, सुनाइए, फंड के हिसाब से",
          items: [
            { label: "हिसाब दिखाइए", primary: true, do: { kind: "receipt", id: "r-j12" } },
            { label: "सुनाइए", do: { kind: "ask", text: "सुनाइए" } },
            { label: "फंड के हिसाब से", do: { kind: "ask", text: "फंड के हिसाब से" } },
          ],
        },
      ],
    },
  ],
};
