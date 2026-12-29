import type { GalleryCase } from "../uiTypes";
import { makeDemoColumns } from "./live-lives-college";

export const liveLivesRetirement: GalleryCase = {
  name: "live-lives-retirement",
  chips: [],
  turns: [],
  lives: {
    title: "1,000 lives, after you stop work",
    activeKey: "retire",
    lookingAt: "your retirement",
    memberName: "Rohan",
    question: "If I stop work, will the money last?",
    subtitle: "Say you stop with half in shares and half in steady funds. Your spending rises 6% a year.",
    mode: "spend",
    sliders: [
      { key: "spend_monthly", label: "You spend each month, today’s prices", min: "20000", max: "200000", step: "5000", value: "60000", shown: "₹60,000" },
      { key: "years", label: "It must last", min: "10", max: "30", step: "1", value: "25", shown: "25 years" },
      { key: "pot", label: "Money when you stop", min: "50", max: "400", step: "5", value: "150", shown: "₹1.50 crore" },
    ],
    todayPricesNote: "",
    lives: {
      total: 1000,
      reached: 624,
      columns: makeDemoColumns(624, "Runs out early", "Lots left over"),
      markers: [{ label: "Lasts 25 years", at: "25" }],
      tiles: [
        { label: "Lives where it lasts", value: "624 of 1,000" },
        { label: "The middle life", value: "₹90.2 lakh left" },
        { label: "1 in 10 do worse than", value: "Out in year 20" },
      ],
      per_goal: [],
      sentence: "624 of 1,000 lives last 25 years.",
      help: null,
      months_of_history: 36,
    },
  },
};
