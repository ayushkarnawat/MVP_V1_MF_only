import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import sgbJson from "./fixtures/gold_holding_sgb.json";
import physicalJson from "./fixtures/gold_holding_physical.json";
import family from "./fixtures/gold_dashboard_family.json";
import { GoldHoldingHeader } from "./GoldHoldingHeader";
import { PhysicalDetail } from "./PhysicalDetail";
import { SgbDetail } from "./SgbDetail";
import type { GoldHoldingDetail } from "./types";

const sgb = sgbJson as unknown as GoldHoldingDetail;
const physical = physicalJson as unknown as GoldHoldingDetail;

afterEach(cleanup);

it("shows weight and purity in physical holding header sub-line (G10-1)", () => {
  render(<GoldHoldingHeader data={physical} asOf={family.as_of} />);
  expect(screen.getByTestId("gd-detail-owner")).toHaveTextContent("Mrs X · 60 g · 22K");
});

it("includes Maturity in SGB attributes list (G9-1)", () => {
  render(<SgbDetail data={sgb} onCorrectPayment={() => {}} />);
  const attrSection = screen.getByRole("heading", { name: "The twelve attributes" }).closest("section")!;
  const attrTerms = Array.from(attrSection.querySelectorAll("dt")).map((el) => el.textContent);
  expect(attrTerms).toContain("Maturity");
});

it("shows Resale deduction: None applied row beside Add a jeweller quote (G10-2)", () => {
  render(
    <PhysicalDetail
      data={physical}
      price={family.price}
      onTogglePledge={() => {}}
      onAddJewellerQuote={() => {}}
      onOverridePrice={() => {}}
    />,
  );
  expect(screen.getByText("Resale deduction")).toBeInTheDocument();
  expect(screen.getByText(/None applied/)).toBeInTheDocument();
});
