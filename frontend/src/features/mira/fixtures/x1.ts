import type { GalleryCase } from "../uiTypes";

export const x1: GalleryCase = {
  name: "x1",
  chips: [],
  turns: [],
  sheet: {
    sheet: "second_you",
    id: "sy-1",
    title: "The you who did nothing",
    subtitle: "Rohan, 14 decisions since 2019",
    left: [
      {
        type: "chart",
        chart: "line",
        plain: "Two lines from 2019 to 2026. The you who did nothing ends a little higher.",
        points: [
          { x: "2019", y: "0", y2: "0" },
          { x: "2019 H2", y: "8", y2: "8" },
          { x: "2020 Q1", y: "19", y2: "19" },
          { x: "2020 Q2", y: "13", y2: "13" },
          { x: "2020 Q3", y: "27", y2: "34", label: "You stopped here", tone: "down" },
          { x: "2021", y: "40", y2: "50" },
          { x: "2021 H2", y: "50", y2: "63" },
          { x: "2022", y: "48", y2: "61" },
          { x: "2022 H2", y: "65", y2: "80" },
          { x: "2023", y: "84", y2: "101" },
          { x: "2023 H2", y: "97", y2: "113" },
          { x: "2024", y: "109", y2: "126" },
          { x: "2024 H2", y: "122", y2: "141" },
          { x: "2025", y: "139", y2: "157" },
          { x: "Today", y: "164", y2: "185", label: "Did nothing, ₹22,84,000", amount: "You, ₹21,60,000" },
        ],
      },
      {
        type: "sentence",
        small: true,
        text: "Money you did not invest is counted as cash in your hand, so this is a fair comparison.",
        plain: "Money you did not invest is counted as cash in your hand, so this is a fair comparison.",
      },
    ],
    right: [
      {
        type: "sentence",
        small: true,
        text: "Your decisions so far have cost you",
        plain: "Your decisions so far have cost you",
      },
      {
        type: "figure",
        value: "₹1,24,000",
        tone: "plain",
        plain: "₹1,24,000",
      },
      {
        type: "rows",
        style: "checks",
        plain: "−86k You stopped the SIP, April to September 2020. −61k You left Beacon Large Cap after one bad year, 2022. +23k The other 12 decisions.",
        rows: [
          {
            mark: "nn",
            mark_text: "−86k",
            label: "You stopped the SIP, April to September 2020",
            sub: "₹15,000 a month, six times. The market was already low.",
          },
          {
            mark: "nn",
            mark_text: "−61k",
            label: "You left Beacon Large Cap after one bad year, 2022",
            sub: "The fund you moved to did worse.",
          },
          {
            mark: "ok",
            mark_text: "+23k",
            label: "The other 12 decisions",
            sub: "Most did almost nothing. Two were good.",
          },
        ],
      },
      {
        type: "rows",
        style: "cards",
        plain: "Two decisions did nearly all the damage. Both came right after a fall. In January 2025 you wrote “Panicked in the fall. Waited.” That time, waiting was right.",
        rows: [
          {
            label: "Two decisions did nearly all the damage",
            sub: "Both came right after a fall. In January 2025 you wrote “Panicked in the fall. Waited.” That time, waiting was right.",
          },
        ],
      },
      {
        type: "next",
        style: "foot",
        check: "Your own transactions and daily prices",
        plain: "Show all 14. Remind me next time.",
        items: [
          { label: "Show all 14", primary: true, do: { kind: "sheet", sheet: "second_you", id: "all" } },
          { label: "Remind me next time", do: { kind: "ask", text: "Remind me next time" } },
        ],
      },
    ],
  },
};
