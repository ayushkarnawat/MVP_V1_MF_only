import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatGrams, formatRupees } from "../../lib/format";
import { goldCopy as copy } from "./goldCopy";
import seriesSearch from "./fixtures/sgb_series_search.json";
import sgb from "./fixtures/gold_holding_sgb.json";
import physical from "./fixtures/gold_holding_physical.json";
import etfSearch from "./fixtures/gold_etf_search.json";
import { AddGoldFlow } from "./AddGoldFlow";
import { GoldTypeStep } from "./GoldTypeStep";
import { SgbStep } from "./SgbStep";
import { EtfStep } from "./EtfStep";
import { GoldPurchaseStep } from "./GoldPurchaseStep";

const ddmmyyyy = (iso: string) => iso.split("-").reverse().join("/");
import { GoldReviewStep } from "./GoldReviewStep";

afterEach(cleanup);

const members = [...sgb.holding.owners, ...physical.holding.owners].map(owner => ({ id: owner.member_id, name: owner.name }));

it("step indicator shows Type, Details, Review", () => {
  const onChange = vi.fn();
  const type = render(<GoldTypeStep members={members} value={{ gold_type: "physical", member_id: members[1].id, held_in: "locker_home" }} onChange={onChange} />);
  for (const label of Object.values(copy.types)) expect(screen.getByRole("button", { name: label })).toBeInTheDocument();
  expect(screen.getByLabelText(/Owner/)).toHaveValue(members[1].id);
  fireEvent.click(screen.getByRole("button", { name: copy.types.sgb }));
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ gold_type: "sgb" }));
  type.unmount();
  render(<AddGoldFlow members={members} initialStep={1} initialValues={{}} onSave={vi.fn()} onCancel={vi.fn()} />);
  const indicator = screen.getByTestId("gd-add-steps");
  expect(within(indicator).getAllByRole("listitem").map(item => item.textContent?.replace(/^[1-3]\s*/, ""))).toEqual([...copy.steps]);
  expect(within(indicator).getByText(copy.steps[0]).closest("li")).toHaveAttribute("aria-current", "step");
});

it("SGB search box fills series, issue date, price, rate (V1)", async () => {
  const onSearch = vi.fn().mockResolvedValue(seriesSearch);
  const onChange = vi.fn();
  const view = render(<SgbStep value={{ grams: sgb.holding.quantity }} onSearch={onSearch} onChange={onChange} />);
  fireEvent.change(screen.getByRole("searchbox", { name: /Which SGB/ }), { target: { value: "april 2020" } });
  await waitFor(() => expect(onSearch).toHaveBeenCalledWith("april 2020"));
  for (const series of seriesSearch.series) expect(await screen.findByRole("button", { name: new RegExp(series.name) })).toBeInTheDocument();
  const first = seriesSearch.series[0];
  fireEvent.click(screen.getByRole("button", { name: new RegExp(first.name) }));
  expect(screen.getByLabelText("Investment name")).toHaveValue(first.name);
  expect(screen.getByLabelText("Issue date")).toHaveValue(ddmmyyyy(first.issue_date));
  expect(screen.getByLabelText("Issue price")).toHaveValue(first.issue_price);
  expect(screen.getByLabelText("Interest rate")).toHaveValue(first.rate_pct);
  expect(screen.getByLabelText("Maturity")).toHaveValue(ddmmyyyy(first.maturity_date));
  expect(screen.getByLabelText("Early redemption from")).toHaveValue(ddmmyyyy(first.first_premature_date));
  expect(screen.getByLabelText("Investment name")).not.toHaveAttribute("readonly");
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ sgb_series_id: first.id }));
  view.unmount();
  // The unchanged golden has null online prices; exercise a supplied online quote separately.
  const online = { ...first, online_price: "4589" };
  render(<SgbStep value={{ grams: sgb.holding.quantity, series: online }} onSearch={onSearch} onChange={onChange} />);
  fireEvent.click(screen.getByRole("button", { name: /Applied online/ }));
  expect(screen.getByLabelText("Purchase price")).toHaveValue(online.online_price);
  expect(screen.getByLabelText("Issue price")).toHaveValue(first.issue_price);
  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ bought_online_discount: true, purchase_price: online.online_price }));
});

it("ETF step shows grams-per-unit auto field", async () => {
  const onSearch = vi.fn().mockResolvedValue(etfSearch);
  const onChange = vi.fn();
  render(<EtfStep value={{ units: "6000" }} onSearch={onSearch} onChange={onChange} />);
  fireEvent.change(screen.getByRole("searchbox", { name: /Investment name/ }), { target: { value: "Gold BeES" } });
  await waitFor(() => expect(onSearch).toHaveBeenCalledWith("Gold BeES"));
  const scheme = etfSearch.schemes[0];
  fireEvent.click(await screen.findByRole("button", { name: scheme.name }));
  expect(screen.getByLabelText("Gram factor per unit")).toHaveValue(scheme.gram_factor);
  expect(screen.getByTestId("gd-etf-gram-factor")).toHaveTextContent("auto");
  expect(screen.getByTestId("gd-etf-price-source")).toHaveTextContent("NAV");
  expect(screen.getByTestId("gd-etf-price-source")).toHaveTextContent("AMFI");
  expect(screen.getByTestId("gd-etf-price-source")).toHaveTextContent(formatRupees(scheme.nav));
  expect(screen.getByTestId("gd-etf-price-source")).not.toHaveTextContent(/closing price/i);
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ scheme_id: scheme.scheme_id, gram_factor: scheme.gram_factor }));
});

it("purchase step supports more than one purchase", () => {
  const purchases = [
    { date: "2022-03-12", units: "2000", price: "46.20", amount: "92400" },
    { date: "2024-01-10", units: "2000", price: "54.80", amount: "109600" },
    { date: "2025-10-15", units: "2000", price: "104.50", amount: "209000" },
  ];
  const onChange = vi.fn();
  render(<GoldPurchaseStep purchases={purchases} totals={{ units: "6000", average_price: "68.50", amount: "411000" }} onChange={onChange} onBack={vi.fn()} onReview={vi.fn()} />);
  const table = screen.getByRole("table");
  for (const name of ["Date", "Units", "Price per unit", "Amount"]) expect(within(table).getByRole("columnheader", { name })).toBeInTheDocument();
  for (const row of purchases) expect(within(table).getByDisplayValue(ddmmyyyy(row.date))).toBeInTheDocument();
  const total = screen.getByTestId("gd-purchase-total");
  expect(total).toHaveTextContent("Holding total");
  expect(total).toHaveTextContent("6,000");
  expect(total).toHaveTextContent(formatRupees("68.50") + " average");
  expect(total).toHaveTextContent(formatRupees("411000"));
  fireEvent.click(screen.getByRole("button", { name: "+ Add another purchase" }));
  expect(onChange).toHaveBeenCalledWith([...purchases, { date: "", units: "", price: "", amount: "" }]);
});

it("review step shows fine grams and value", () => {
  const onSave = vi.fn();
  render(<GoldReviewStep data={physical} onSave={onSave} onBack={vi.fn()} />);
  expect(screen.getByTestId("gd-review-fine-grams")).toHaveTextContent(formatGrams(physical.holding.fine_grams));
  expect(screen.getByTestId("gd-review-value")).toHaveTextContent(formatRupees(physical.holding.value));
  expect(screen.getByText(physical.holding.name, { exact: false })).toBeInTheDocument();
  expect(screen.getByText(copy.disclaimer)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Save holding" }));
  expect(onSave).toHaveBeenCalledOnce();
});
