import { fxEquityDefault } from "../../xray/fixtures/xrayFixtures";
import type { FundXray } from "../../xray/xrayTypes";

export const fxByFund: FundXray = {
  ...structuredClone(fxEquityDefault),
  by_fund: [
    {
      scheme_id: "alpha", name: "Alpha Flexi Cap", value: "1125000", holdings_count: 64, this_month: "changes:6",
      top_three: [{ name: "HDFC Bank", weight: "8.2" }, { name: "ICICI Bank", weight: "5.9" }, { name: "Infosys", weight: "5.1" }],
    },
    {
      scheme_id: "beacon", name: "Beacon Large Cap", value: "860000", holdings_count: 32, this_month: "no_changes",
      top_three: [{ name: "HDFC Bank", weight: "9.4" }, { name: "Reliance", weight: "8.1" }, { name: "ICICI Bank", weight: "7.0" }],
    },
    {
      scheme_id: "delta", name: "Delta Short Duration", value: "610000", holdings_count: 41, this_month: "debt_fund",
      top_three: [{ name: "7.18% GOI 2033", weight: "11.2" }, { name: "NABARD 2028", weight: "3.1" }],
    },
    {
      scheme_id: "crest", name: "Crest Mid Cap", value: "540000", holdings_count: 71, this_month: "changes:7",
      top_three: [{ name: "Persistent", weight: "2.8" }, { name: "Cummins", weight: "1.9" }, { name: "Max Healthcare", weight: "1.4" }],
    },
    {
      scheme_id: "echo", name: "Echo ELSS Tax Saver", value: "410000", holdings_count: 44, this_month: "not_in_top3",
      top_three: [{ name: "Kotak Bank", weight: "3.6" }, { name: "Sun Pharma", weight: "3.4" }, { name: "Infosys", weight: "3.1" }],
    },
  ],
};
