import type { GalleryCase } from "../uiTypes";

export const n5: GalleryCase = {
  name: "n5",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  heard: {
    text: "Papa ke portfolio mein gold kitna hai?",
    chips: [
      { kind: "person", key: "suresh", label: "Suresh (Papa)" },
      { kind: "fund", key: "gold", label: "Gold" },
      { kind: "period", key: "today", label: "Today" },
    ],
  },
  talkButton: true,
  placeholder: "Type, or hold to talk",
  turns: [
    {
      id: "t-n5",
      thread_id: "th-n5",
      language: "en",
      question: "Papa ke portfolio mein gold kitna hai?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      heard: true,
      blocks: [
        {
          type: "figure",
          value: "₹5,54,800",
          tone: "plain",
          plain: "₹5,54,800",
        },
        {
          type: "sentence",
          text: "पापा का पूरा पोर्टफोलियो गोल्ड फंड में है। इस महीने **₹14,600** बढ़ा।",
          plain: "पापा का पूरा पोर्टफोलियो गोल्ड फंड में है। इस महीने ₹14,600 बढ़ा।",
        },
        {
          type: "next",
          style: "foot",
          check: "24 दिसंबर के दाम। लिखने के बाद आवाज़ मिटा दी गई।",
          plain: "24 दिसंबर के दाम। लिखने के बाद आवाज़ मिटा दी गई।",
          items: [
            { label: "सुनाइए", do: { kind: "ask", text: "सुनाइए" } },
            { label: "हिसाब दिखाइए", do: { kind: "receipt", id: "r-n5" } },
          ],
        },
      ],
    },
  ],
};
