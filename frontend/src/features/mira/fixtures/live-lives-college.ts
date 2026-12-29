import type { LivesOut } from "../types";
import type { GalleryCase, LivesGoalRow } from "../uiTypes";

export function makeDemoColumns(reached: number, fromLabel = "₹0", toLabel = "₹84 lakh or more"): LivesOut["columns"] {
  const weights = [
    1, 1, 2, 3, 5, 8, 12, 18, 26, 36, 46, 54, 60, 62, 58, 52, 48, 44, 40, 36, 33, 30,
    27, 24, 22, 20, 18, 16, 14, 12, 11, 9, 8, 7, 6, 5, 4, 3, 3, 2, 2, 1, 1, 1,
  ];
  const totalW = weights.reduce((a, b) => a + b, 0);
  const counts = weights.map(w => Math.round((w / totalW) * 1000));
  let diff = 1000 - counts.reduce((a, b) => a + b, 0);
  counts[13] += diff;

  let nextId = 1;
  let greenLeft = reached;
  const splitIdx = Math.max(1, Math.min(42, Math.round(((1000 - reached) / 1000) * 44)));
  return counts.map((cnt, idx) => {
    const ok = idx >= splitIdx && greenLeft > 0;
    const ids: number[] = [];
    for (let i = 0; i < cnt; i++) {
      ids.push(nextId++);
    }
    if (ok) greenLeft = Math.max(0, greenLeft - cnt);
    return {
      from: idx === 0 ? fromLabel : "",
      to: idx === counts.length - 1 ? toLabel : "",
      ok,
      life_ids: ids,
    };
  });
}

export const ALL_DEMO_GOALS: LivesGoalRow[] = [
  {
    goal_id: "car",
    name: "Car",
    label: "Car, ₹6 lakh",
    when: "3 years",
    sub: "Alone 1000. With the rest 1000.",
    movable: true,
    on: true,
  },
  {
    goal_id: "house",
    name: "House",
    label: "House, ₹20 lakh",
    when: "4 years",
    sub: "Alone 1000. With the rest 995.",
    movable: true,
    on: true,
  },
  {
    goal_id: "college",
    name: "College",
    label: "College, ₹35 lakh",
    when: "5.5 years",
    sub: "Alone 974. With the rest 440. The date cannot move.",
    movable: false,
    on: true,
  },
];

export const liveLivesCollege: GalleryCase = {
  name: "live-lives-college",
  chips: [],
  turns: [],
  lives: {
    title: "1,000 lives, from today to Aarav’s college",
    activeKey: "college",
    lookingAt: "Aarav’s college",
    memberName: "Rohan",
    question: "Will Aarav’s college money be enough?",
    subtitle: "You have ₹12 lakh for it today. Move these and watch the dots.",
    mode: "save",
    sliders: [
      { key: "monthly", label: "SIP each month", min: "0", max: "50000", step: "1000", value: "15000", shown: "₹15,000" },
      { key: "years", label: "Fees are due", min: "3", max: "10", step: "0.5", value: "5.5", shown: "in 5.5 years" },
      { key: "amount", label: "The fees", min: "15", max: "60", step: "1", value: "35", shown: "₹35 lakh" },
    ],
    todayPricesNote: "About ₹25.4 lakh at today’s prices, if they rise 6% a year.",
    lives: {
      total: 1000,
      reached: 390,
      columns: makeDemoColumns(390),
      markers: [{ label: "The college fees, ₹35 lakh", at: "3500000" }],
      tiles: [
        { label: "Lives that reach the fees", value: "390 of 1,000" },
        { label: "The middle life ends with", value: "₹31.8 lakh" },
        { label: "1 in 10 end below", value: "₹21.4 lakh" },
      ],
      per_goal: [],
      sentence: "390 of 1,000 lives reach the fees.",
      help: null,
      months_of_history: 36,
    },
  },
};
