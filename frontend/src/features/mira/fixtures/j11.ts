import type { Point } from "../types";
import type { GalleryCase } from "../uiTypes";

const JAN_POINTS: Point[] = Array.from({ length: 31 }, (_, idx) => {
  const day = String(idx + 1);
  if (day === "5") return { x: day, y: "65300", y2: "4", tone: "warn", amount: "65,300" };
  if (day === "11") return { x: day, y: "10000", y2: "4", tone: "up", amount: "10,000" };
  if (day === "12") return { x: day, y: "24600", y2: "4", tone: "up", amount: "24,600" };
  if (day === "15") return { x: day, y: "4500", y2: "4", tone: "up", amount: "4,500" };
  return { x: day, y: "0", y2: "4" };
});

export const j11: GalleryCase = {
  name: "j11",
  chips: [],
  turns: [],
  sheet: {
    sheet: "month",
    id: "2027-01",
    title: "What leaves in January",
    subtitle: "The whole family",
    left: [
      { type: "figure", value: "₹1,04,400", tone: "plain", caption: "across 6 payments", plain: "₹1,04,400 across 6 payments" },
      { type: "chart", chart: "month", points: JAN_POINTS, plain: "January calendar" },
    ],
    right: [
      { type: "missing", title: "5 January is the heavy day", text: "₹65,300 leaves on one day, for Rohan and Meera.", plain: "5 January is the heavy day ₹65,300 leaves on one day, for Rohan and Meera." },
      {
        type: "rows",
        style: "checks",
        plain: "Payments",
        rows: [
          { label: "5 Jan: ₹65,300", sub: "Home loan EMI ₹42,300, Rohan’s SIP ₹15,000, Meera’s SIP ₹8,000", mark: "ok", mark_text: "3" },
          { label: "11 Jan: ₹10,000", sub: "Rohan’s SIP. The 10th is a Sunday, so it is likely to go on Monday.", mark: "ok", mark_text: "1" },
          { label: "12 Jan: ₹24,600", sub: "Suresh’s LIC premium. You told me this one.", mark: "ok", mark_text: "1" },
          { label: "15 Jan: ₹4,500", sub: "Maintenance for the Whitefield flat", mark: "ok", mark_text: "1" },
          { label: "Not included", sub: "Card bills and anything else only your bank knows", mark: "nn", mark_text: "–" },
        ],
      },
      {
        type: "next",
        style: "foot",
        plain: "Remind me 2 days before Add a payment See February",
        items: [
          { label: "Remind me 2 days before", primary: true, do: { kind: "ask", text: "Remind me 2 days before" } },
          { label: "Add a payment", do: { kind: "ask", text: "Add a payment" } },
          { label: "See February", do: { kind: "sheet", sheet: "month", id: "2027-02" } },
        ],
      },
    ],
  },
};
