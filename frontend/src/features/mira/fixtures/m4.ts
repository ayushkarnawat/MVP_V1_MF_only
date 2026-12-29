import type { GalleryCase } from "../uiTypes";

export const m4: GalleryCase = {
  name: "m4",
  page: "overview",
  chips: [
    { kind: "page", key: "overview", label: "Overview" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "आगे पूछिए",
  turns: [
    {
      id: "t-m4",
      thread_id: "th-m4",
      language: "hi",
      question: "Beacon ki SIP band karu ya chalne du?",
      route: "advice_rule",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "यह फ़ैसला आपका है। Unifolio निवेश की सलाह नहीं दे सकता। इस SIP के तथ्य ये हैं:",
          plain: "यह फ़ैसला आपका है। Unifolio निवेश की सलाह नहीं दे सकता। इस SIP के तथ्य ये हैं:",
        },
        {
          type: "rows",
          style: "facts",
          plain: "हर महीने ₹10,000, अब तक 31 किस्तें, कुल लगाया ₹3,10,000, आज की कीमत ₹3,64,200",
          rows: [
            { label: "हर महीने", value: "₹10,000" },
            { label: "अब तक", value: "31 किस्तें" },
            { label: "कुल लगाया", value: "₹3,10,000" },
            { label: "आज की कीमत", value: "₹3,64,200" },
          ],
        },
        {
          type: "sentence",
          text: "इस दौरान सबसे बड़ी गिरावट **14.2%** थी।",
          plain: "इस दौरान सबसे बड़ी गिरावट 14.2% थी।",
        },
        {
          type: "next",
          style: "foot",
          check: "सभी आँकड़े जाँचे गए। 24 दिसंबर के दाम।",
          plain: "हिसाब दिखाइए. SIP का इतिहास खोलिए.",
          items: [
            { label: "हिसाब दिखाइए", do: { kind: "receipt", id: "r-m4" } },
            { label: "SIP का इतिहास खोलिए", do: { kind: "open", href: "/portfolio/mutual-funds" } },
          ],
        },
      ],
    },
  ],
};
