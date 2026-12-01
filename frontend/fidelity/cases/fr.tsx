import { Greeting } from "@/features/home/sections/Greeting";
import type { SummaryResponse } from "@/features/home/types";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const fxCurrentSummary: SummaryResponse = {
  scope: "aggregate",
  member_id: null,
  nav_as_of: "2026-11-30",
  partial: false,
  missing_funds: [],
  computed_at: "2026-11-30T10:42:00+05:30",
  display_name: "Asha",
  greeting: "evening",
  scope_label: "Your family portfolio",
  change_amount: "1200.00",
  change_pct: "0.23",
  direction: "up",
  status_phrase: "up ₹1,200 (0.23%)",
  since_label: "today",
  since_date: null,
  top_contributor: "Alpha Flexi Cap",
  top_contributor_scheme_id: "alpha-flexi",
  members_connected: 3,
  members_total: 3,
  data_line: "Data from 3 of 3 family members",
  has_holdings: true,
  total_value: "1840000.00",
  members: [
    { id: "rahul", name: "Rahul", has_data: true },
    { id: "priya", name: "Priya", has_data: true },
    { id: "asha", name: "Asha", has_data: true },
  ],
};

export const cases: FidelityCase[] = [
  {
    id: "FR/01",
    set: "FR",
    state: 1,
    render: () =>
      withApp(
        <div className="p-6">
          <Greeting status="data" summary={fxCurrentSummary} onImport={() => {}} />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "04/01",
    set: "04",
    state: 1,
    render: () =>
      withApp(
        <div className="p-6">
          <Greeting status="data" summary={fxCurrentSummary} onImport={() => {}} />
        </div>,
        { path: "/home" },
      ),
  },
];
