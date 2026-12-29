import type { GalleryCase } from "../uiTypes";

export const x2: GalleryCase = {
  name: "x2",
  page: "mutual-funds",
  chips: [
    { kind: "page", key: "mutual-funds", label: "Mutual funds" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "Ask about your money",
  turns: [
    {
      id: "t-x2",
      thread_id: "th-x2",
      language: "en",
      question: "Nobody asked. I noticed.",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "You and Papa are on opposite sides of the same fund.",
          plain: "You and Papa are on opposite sides of the same fund.",
        },
        {
          type: "rows",
          style: "opposite",
          plain: "Rohan, 3 November Sold ₹1,50,000, Bharat Bluechip, Suresh, on the 7th of every month Buys ₹10,000",
          rows: [
            { sub: "Rohan, 3 November", label: "Sold ₹1,50,000", value: "Bharat Bluechip" },
            { sub: "Suresh, on the 7th of every month", label: "Buys ₹10,000" },
          ],
        },
        {
          type: "sentence",
          text: "So the family still owns it. It only paid to move it from one person to another.",
          plain: "So the family still owns it. It only paid to move it from one person to another.",
        },
        {
          type: "rows",
          style: "lines",
          plain: "Exit load on your sale ₹1,500, Tax on your sale ₹3,744, What the family paid for no change ₹5,244",
          rows: [
            { label: "Exit load on your sale", value: "₹1,500" },
            { label: "Tax on your sale", value: "₹3,744" },
            { label: "What the family paid for no change", value: "₹5,244", total: true },
          ],
        },
        {
          type: "sentence",
          text: "If you sold because you had lost faith in it, tell Papa why. If not, one of you can stop.",
          plain: "If you sold because you had lost faith in it, tell Papa why. If not, one of you can stop.",
        },
        {
          type: "next",
          style: "foot",
          check: "Uses only what each adult has shared with you.",
          plain: "Write to Papa. You are both right.",
          items: [
            { label: "Write to Papa", primary: true, do: { kind: "draft", title: "To Papa", text: "Papa, we both changed our Bharat Bluechip plan this month. Shall we look at it together on Sunday?" } },
            { label: "You are both right", do: { kind: "react", target: "turn", id: "t-x2", value: "both_right" } },
          ],
        },
      ],
    },
  ],
};
