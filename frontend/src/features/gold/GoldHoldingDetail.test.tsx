import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { pickDate } from "@/test/pickDate";
import { afterEach, expect, it, vi } from "vitest";
import { formatDate, formatGrams, formatRupees } from "../../lib/format";
import sgbJson from "./fixtures/gold_holding_sgb.json";
import physicalJson from "./fixtures/gold_holding_physical.json";
import fundJson from "./fixtures/gold_holding_fund_link.json";
import stale from "./fixtures/gold_stale.json";
import family from "./fixtures/gold_dashboard_family.json";
import { GoldHoldingHeader } from "./GoldHoldingHeader";
import { SgbDetail } from "./SgbDetail";
import { PhysicalDetail } from "./PhysicalDetail";
import { StalePriceSheet } from "./StalePriceSheet";
import { GoldFundLinkCard } from "./GoldFundLinkCard";
import type { GoldHoldingDetail } from "./types";

// JSON fixtures widen string-union fields (gold_type, status) to string; the components want the unions.
const sgb = sgbJson as unknown as GoldHoldingDetail;
const physical = physicalJson as unknown as GoldHoldingDetail;
const fund = fundJson as unknown as GoldHoldingDetail;

afterEach(cleanup);

it("SGB detail shows early-exit badge and interest schedule", () => {
  const onCorrectPayment = vi.fn();
  const view = render(<>
    <GoldHoldingHeader data={sgb} asOf={family.as_of} />
    <SgbDetail data={sgb} onCorrectPayment={onCorrectPayment} />
  </>);
  expect(screen.getByRole("heading", { name: sgb.holding.name })).toBeInTheDocument();
  expect(screen.getByTestId("gd-detail-owner")).toHaveTextContent(sgb.holding.owners[0].name);
  expect(screen.getByText("Early exit open")).toBeInTheDocument();
  const table = within(screen.getByRole("table", { name: "Interest schedule" }));
  expect(table.getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(["Interest dates", "Amount", "Source"]);
  const rows = table.getAllByRole("row").slice(1);
  expect(rows).toHaveLength(sgb.schedule.length);
  sgb.schedule.forEach((payment, index) => {
    expect(rows[index]).toHaveTextContent(formatDate(payment.date));
    expect(rows[index]).toHaveTextContent(formatRupees(payment.amount));
    expect(rows[index]).toHaveTextContent(payment.source);
  });
  expect(screen.getByTestId("gd-detail-maturity")).toHaveTextContent(formatDate(sgb.maturity_date));
  fireEvent.click(screen.getByRole("button", { name: "Correct a payment" }));
  expect(onCorrectPayment).toHaveBeenCalledOnce();
  view.rerender(<GoldHoldingHeader data={sgb} asOf="2025-04-27" />);
  expect(screen.queryByText("Early exit open")).not.toBeInTheDocument();
});

it("physical detail shows honest number and pledge", () => {
  const onTogglePledge = vi.fn();
  const onAddJewellerQuote = vi.fn();
  const onOverridePrice = vi.fn();
  const props = { data: physical, price: family.price, onTogglePledge, onAddJewellerQuote, onOverridePrice };
  const view = render(<PhysicalDetail {...props} />);
  expect(screen.getByText("Why this number")).toBeInTheDocument();
  expect(screen.getByTestId("gd-physical-honest-number")).toHaveTextContent(formatRupees(physical.honest_number));
  expect(screen.getByTestId("gd-physical-calculation")).toHaveTextContent(formatGrams(physical.holding.fine_grams!));
  expect(screen.getByTestId("gd-physical-calculation")).toHaveTextContent("×");
  expect(screen.getByTestId("gd-physical-calculation")).toHaveTextContent(formatRupees(family.price.price_per_g));
  expect(screen.getByRole("switch", { name: "Pledged" })).not.toBeChecked();
  fireEvent.click(screen.getByRole("switch", { name: "Pledged" }));
  expect(onTogglePledge).toHaveBeenLastCalledWith(true);
  view.rerender(<PhysicalDetail {...props} data={{ ...physical, pledged: true }} lender="Local bank" outstanding="200000" />);
  expect(screen.getByRole("switch", { name: "Pledged" })).toBeChecked();
  expect(screen.getByLabelText("Lender")).toHaveValue("Local bank");
  expect(screen.getByTestId("gd-physical-outstanding")).toHaveTextContent(formatRupees("200000"));
  fireEvent.click(screen.getByRole("switch", { name: "Pledged" }));
  expect(onTogglePledge).toHaveBeenLastCalledWith(false);
  fireEvent.click(screen.getByRole("button", { name: "Add a jeweller quote" }));
  expect(onAddJewellerQuote).toHaveBeenCalledOnce();
});

it("stale price shows override link and sheet saves a manual price (G11)", () => {
  const onOverridePrice = vi.fn();
  const onSave = vi.fn();
  const onClose = vi.fn();
  const view = render(<PhysicalDetail data={physical} price={stale.price} onTogglePledge={vi.fn()} onAddJewellerQuote={vi.fn()} onOverridePrice={onOverridePrice} />);
  const banner = screen.getByTestId("gd-stale-banner");
  expect(banner).toHaveTextContent(stale.price.stale_business_days + " business days");
  fireEvent.click(screen.getByRole("button", { name: "Override price" }));
  expect(onOverridePrice).toHaveBeenCalledOnce();
  view.rerender(<StalePriceSheet open holding={physical.holding} onSave={onSave} onClose={onClose} />);
  const sheet = within(screen.getByRole("dialog", { name: "Override price · " + physical.holding.name }));
  expect(onSave).not.toHaveBeenCalled();
  fireEvent.change(sheet.getByLabelText(/Price per gram of fine gold/), { target: { value: "15200" } });
  pickDate(sheet.getByLabelText(/As on/), "2026-09-30");
  fireEvent.change(sheet.getByLabelText("Note"), { target: { value: "Jeweller buy-back quote" } });
  fireEvent.click(sheet.getByRole("button", { name: "Save override" }));
  expect(onSave).toHaveBeenCalledWith({ price_per_g: "15200", as_of: "2026-09-30", note: "Jeweller buy-back quote" });
  fireEvent.click(sheet.getByRole("button", { name: "Cancel" }));
  expect(onClose).toHaveBeenCalledOnce();
  view.rerender(<StalePriceSheet open={false} holding={physical.holding} onSave={onSave} onClose={onClose} />);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

it("Gold Fund link opens fund page (G12)", () => {
  const onOpenFund = vi.fn();
  render(<GoldFundLinkCard data={fund} onOpenFund={onOpenFund} />);
  expect(screen.getByText(fund.holding.name)).toBeInTheDocument();
  expect(screen.getByText("From MF statement")).toBeInTheDocument();
  for (const name of ["Edit", "Add purchase", "Record sale", "Override price"]) {
    expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name })).not.toBeInTheDocument();
  }
  fireEvent.click(screen.getByRole("button", { name: "View in Mutual Funds" }));
  expect(onOpenFund).toHaveBeenCalledWith(fund.holding.id);
});
