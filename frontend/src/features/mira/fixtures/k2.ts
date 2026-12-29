import type { GalleryCase } from "../uiTypes";

export const k2: GalleryCase = {
  name: "k2",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "all" },
    { kind: "period", key: "since-thursday", label: "since Thursday" },
  ],
  placeholder: "Ask about your money",
  turns: [
    {
      id: "t-k2",
      thread_id: "th-k2",
      language: "en",
      question: "How do you know it was the chip news?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "rows",
          style: "timeline",
          plain: "Detective steps",
          rows: [
            { label: "Noticed", sub: "Nova fell 1.5% while your other funds rose. That is unusual." },
            { label: "Guess 1: a problem in the fund", sub: "No. Similar technology funds fell 1.4%.", mark: "x" },
            { label: "Guess 2: the whole market fell", sub: "No. The broad market rose 0.4%.", mark: "x" },
            { label: "Guess 3: IT shares", sub: "Likely. IT shares fell 2.6%, and two news reports give the same reason.", mark: "ok" },
            { label: "Who it touches", sub: "Rohan, Meera and Suresh, through three funds." },
            { label: "Still open", sub: "The US fell again on Friday night. Indian prices will show that tonight.", mark: "q" },
          ],
        },
        {
          type: "chart",
          chart: "sure",
          plain: "How sure: Fairly sure (72%)",
          points: [{ x: "How sure", y: "72", label: "Fairly sure" }],
        },
        {
          type: "next",
          style: "foot",
          check: "9 figures checked. A likely reason, not proof.",
          plain: "9 figures checked. A likely reason, not proof.",
          items: [],
        },
      ],
    },
  ],
};
