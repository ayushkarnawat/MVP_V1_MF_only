import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { EstimateCard } from "./EstimateCard";
import { report, slabNotSet } from "../fixtures/taxGainsFixtures";
it("07/1 displays cess from the response and preserves estimate line keys", () => {
  render(<EstimateCard data={report.data} />);
  expect(screen.getByTestId("mf-tg-estimate")).toHaveTextContent("Cess 4%₹645");
  expect(screen.getAllByTestId("mf-tg-estimate-line").map(x => x.dataset.key)).toEqual(["ltcg_above_exemption", "equity_stcg", "slab_gains", "cess"]);
});
it("07/3 links the missing slab to Rahul's Tax Information", () => {
  render(<EstimateCard data={slabNotSet.data} />);
  expect(screen.getByTestId("mf-tg-slab-link")).toHaveAttribute("href", `/profile/tax?member=${slabNotSet.data.slab_missing[0].member_id}`);
});
