import type { GalleryCase } from "../uiTypes";

export const n3: GalleryCase = {
  name: "n3",
  chips: [],
  turns: [],
  promises: {
    listTitle: "Four promises",
    toldLine: "Told on 9 December 2026 by the insurance agent",
    clock: {
      bold: "12 days left",
      text: "to return this policy, if the 30-day rule applies to it. Ends 9 January 2027.",
    },
    selectedId: "p1",
    promises: [
      {
        id: "p1",
        about: "Health policy",
        person: "Meera",
        promised: "No limit on room rent",
        found: "₹5,000 a day",
        status: "differs",
        return_by: "2027-01-09",
        document: { id: "doc-1", name: "Health policy", page: 14 },
      },
      {
        id: "p2",
        about: "3-year deposit",
        person: "Suresh",
        promised: "7.4% a year",
        found: "7.4% a year",
        status: "matches",
        return_by: null,
        document: null,
      },
      {
        id: "p3",
        about: "Beacon Large Cap switch",
        person: "Rohan",
        promised: "No charge to switch",
        found: "Exit load",
        status: "differs",
        return_by: null,
        document: null,
      },
      {
        id: "p4",
        about: "Guaranteed plan",
        person: "Rohan",
        promised: "₹20 lakh in year 20",
        found: null,
        status: "waiting",
        return_by: null,
        document: null,
      },
    ],
  },
};
