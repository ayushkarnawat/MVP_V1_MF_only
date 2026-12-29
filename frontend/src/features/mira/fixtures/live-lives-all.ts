import type { GalleryCase } from "../uiTypes";
import { ALL_DEMO_GOALS, makeDemoColumns } from "./live-lives-college";
import { liveLivesRetirement } from "./live-lives-retirement";

export const liveLivesAll: GalleryCase = {
  name: "live-lives-all",
  chips: [],
  turns: [],
  lives: {
    title: "1,000 lives, all your goals at once",
    activeKey: "all",
    lookingAt: "all your goals",
    memberName: "Rohan",
    question: "Can we have all of it?",
    subtitle: "Alone, each goal may look fine. But it is the same money: ₹22 lakh today.",
    mode: "all",
    sliders: liveLivesRetirement.lives!.sliders,
    todayPricesNote: "",
    savingSlider: {
      key: "monthly",
      label: "Saving each month",
      min: "0",
      max: "100000",
      step: "1000",
      value: "33000",
      shown: "₹33,000",
    },
    allGoals: ALL_DEMO_GOALS,
    allHelp: "**What helps most:** ₹5,000 more each month. That makes it 535 of 1,000.",
    lives: {
      total: 1000,
      reached: 440,
      columns: makeDemoColumns(440, "Short by ₹25 lakh", "₹44 lakh left"),
      markers: [{ label: "All paid for", at: "0" }],
      tiles: [
        { label: "Lives that pay for all", value: "440 of 1,000" },
        { label: "The middle life", value: "Short ₹2.7 lakh" },
        { label: "1 in 10 do worse than", value: "Short ₹18.8 lakh" },
      ],
      per_goal: [
        { goal_id: "car", name: "Car", alone: 1000, together: 1000 },
        { goal_id: "house", name: "House", alone: 1000, together: 995 },
        { goal_id: "college", name: "College", alone: 974, together: 440 },
      ],
      sentence: "440 of 1,000 lives pay for all goals.",
      help: "**What helps most:** ₹5,000 more each month. That makes it 535 of 1,000.",
      months_of_history: 36,
    },
  },
};
