import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatDataDate } from "../../lib/dataDates";
import { formatPercent, formatRupees } from "../../lib/format";
import type { PriceSourceQuote } from "../assets-shared/PriceSourceLine.props";
import { goldCopy as copy } from "./goldCopy";
import quoteFixture from "./fixtures/gold_price_source.json";
import benchmark from "./fixtures/gold_benchmark.json";
import { PriceSourceSheet } from "./PriceSourceSheet";
import { GoldBenchmarkCard } from "./GoldBenchmarkCard";
import { SameMoneyInGoldCard } from "./SameMoneyInGoldCard";

afterEach(cleanup);

it("price source sheet shows approved rate sentence and never the word IBJA (V5)", () => {
  const quote: PriceSourceQuote = quoteFixture;
  const onClose = vi.fn();
  const view = render(<PriceSourceSheet quote={quote} open onClose={onClose} />);
  const dialog = screen.getByRole("dialog", { name: copy.rateTitle });
  const sheet = within(dialog);
  expect(dialog).toHaveTextContent(copy.rateExplanation);
  expect(dialog).not.toHaveTextContent(/IBJA/i);
  expect(dialog).toHaveTextContent(formatRupees(quote.price_per_g) + " / g");
  expect(dialog).toHaveTextContent(formatDataDate("goldRate", quote.as_of));
  expect(sheet.getByTestId("gx-status-chip")).toHaveTextContent(/indicative/i);
  expect(dialog).toHaveTextContent(copy.rateMethod.replace("{count}", String(quote.inputs_count)));
  expect(sheet.getByTestId("gd-source-inputs")).toHaveTextContent("14");
  expect(sheet.getByText(copy.etfsUsed)).toBeInTheDocument();
  expect(sheet.getByText(copy.spread)).toBeInTheDocument();
  expect(sheet.getByTestId("gd-source-spread")).toHaveTextContent(formatPercent(quote.spread_pct, { digits: 2 }));
  expect(dialog).toHaveTextContent(quoteFixture.last_check.label);
  expect(sheet.getByTestId("gd-source-last-check")).toHaveTextContent("within " + formatPercent(quoteFixture.last_check.within_pct));
  expect(sheet.getByText(copy.purity22k)).toBeInTheDocument();
  expect(sheet.getByTestId("gd-source-22k")).toHaveTextContent(formatRupees(quote.price_22k_per_g));
  fireEvent.click(sheet.getByRole("button", { name: "Close", exact: true }));
  expect(onClose).toHaveBeenCalledOnce();
  view.rerender(<PriceSourceSheet quote={quote} open={false} onClose={onClose} />);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

it('benchmark card shows 1, 3, 5, 10 year and "your gold vs plain 24K gold" (V6)', () => {
  const view = render(<>
    <GoldBenchmarkCard returns={benchmark.returns} />
    <SameMoneyInGoldCard data={benchmark.same_money} familyXirr={benchmark.family_xirr} thisMonth={benchmark.this_month} />
  </>);
  expect(screen.getByText("Gold itself")).toBeInTheDocument();
  for (const [key, label] of [["1Y", "1 year"], ["3Y", "3 years"], ["5Y", "5 years"], ["10Y", "10 years"]] as const) {
    const row = within(screen.getByTestId("gd-benchmark-" + key));
    expect(row.getByText(label)).toBeInTheDocument();
    expect(row.getByText(formatPercent(benchmark.returns[key], { digits: 2 }))).toBeInTheDocument();
  }
  expect(screen.getByText("Your gold vs plain 24K gold")).toBeInTheDocument();
  expect(screen.getByText("Your family gold XIRR")).toBeInTheDocument();
  expect(screen.getByTestId("gd-benchmark-family-xirr")).toHaveTextContent(formatPercent(benchmark.family_xirr, { digits: 2 }));
  expect(screen.getByText("Same rupees in 24K gold")).toBeInTheDocument();
  expect(screen.getByTestId("gd-benchmark-same-money-xirr")).toHaveTextContent(formatPercent(benchmark.same_money.xirr));
  expect(screen.getByText("This month")).toBeInTheDocument();
  expect(screen.getByTestId("gd-benchmark-this-month")).toHaveTextContent(formatRupees(benchmark.this_month.gain));
  expect(screen.getByTestId("gd-benchmark-this-month")).toHaveTextContent(formatPercent(benchmark.this_month.rate_change_pct));
  expect(screen.queryByTestId("gd-benchmark-excluded")).not.toBeInTheDocument();
  view.rerender(<SameMoneyInGoldCard data={{ ...benchmark.same_money, excluded_count: 2 }} familyXirr={benchmark.family_xirr} thisMonth={benchmark.this_month} />);
  expect(screen.getByTestId("gd-benchmark-excluded")).toHaveTextContent("2");
  expect(screen.getByTestId("gd-benchmark-excluded")).toHaveTextContent(/exclud/i);
  view.rerender(<>
    <GoldBenchmarkCard returns={{}} />
    <SameMoneyInGoldCard data={null} familyXirr={null} thisMonth={null} />
  </>);
  expect(screen.queryByText("Gold itself")).not.toBeInTheDocument();
  expect(screen.queryByText("Your gold vs plain 24K gold")).not.toBeInTheDocument();
  expect(screen.queryByText("This month")).not.toBeInTheDocument();
});
