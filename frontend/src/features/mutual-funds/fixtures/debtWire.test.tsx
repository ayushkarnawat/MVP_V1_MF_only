import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DebtCard } from "../allocation/DebtCard";
import type { DebtLookThrough } from "../types";
import { debtClosedFunds, debtHoldings, debtNotCounted, debtSegregation } from "./debtHoldings";
import { yourDebt, yourDebtCreditFunds } from "./yourDebt";
import allocationWire from "./wire/asset_allocation_debt.json";
import holdingsWire from "./wire/holdings_debt.json";

function expectKeys(actual: unknown, sample: unknown) {
  if (sample === null) return;
  if (Array.isArray(sample)) {
    expect(Array.isArray(actual)).toBe(true);
    if (sample.length > 0) for (const row of actual as unknown[]) expectKeys(row, sample[0]);
  } else if (typeof sample === "object") {
    const expected = sample as Record<string, unknown>;
    const row = actual as Record<string, unknown>;
    expect(Object.keys(row).sort()).toEqual(Object.keys(expected).sort());
    for (const key of Object.keys(expected)) expectKeys(row[key], expected[key]);
  }
}

const payload = allocationWire.sections.asset_allocation.payload;
const debt: DebtLookThrough = payload.debt;

describe("yourDebt", () => {
  it("test_fixture_keys_match_wire_sample", () => {
    expectKeys(yourDebt(), payload.debt);
  });
});

describe("yourDebtCreditFunds", () => {
  it("test_fixture_keys_match_wire_sample", () => {
    expectKeys(yourDebtCreditFunds(), payload.debt.credit_funds);
  });
});

describe("debtHoldings", () => {
  it("test_fixture_keys_match_wire_sample", () => {
    expectKeys(debtHoldings(), holdingsWire.holdings);
  });
});

describe("debtClosedFunds", () => {
  it("test_fixture_keys_match_wire_sample", () => {
    expectKeys(debtClosedFunds(), holdingsWire.realized_summary.funds);
  });
});

describe("debtNotCounted", () => {
  it("test_fixture_keys_match_wire_sample", () => {
    expectKeys(debtNotCounted(), holdingsWire.not_counted);
  });
});

describe("debtSegregation", () => {
  it("test_fixture_keys_match_wire_sample", () => {
    expectKeys(debtSegregation(), holdingsWire.holdings.find(row => row.segregation)?.segregation);
  });
});

describe("allocation wire response", () => {
  it("renders maturity percentages without inventing rupee values", () => {
    render(<DebtCard data={debt} />);
    fireEvent.click(screen.getByRole("button", { name: "Maturity" }));
    const bars = screen.getAllByTestId("debt-card-bar");
    expect(bars).toHaveLength(3);
    for (const [index, row] of payload.debt.by_maturity.entries()) {
      expect(bars[index]).toHaveTextContent(row.label);
      expect(bars[index]).toHaveTextContent(`${Number(row.percentage)}%`);
      expect(bars[index]).not.toHaveTextContent(/[₹—]/);
    }
  });

  it("opens the credit drill directly from the response", () => {
    render(<DebtCard data={debt} />);
    fireEvent.click(screen.getByRole("button", { name: "Credit quality" }));
    const rows = within(screen.getByTestId("debt-drill-table")).getAllByRole("row").slice(1);
    expect(rows).toHaveLength(payload.debt.credit_funds.length);
    expect(rows[0]).toHaveTextContent("Invented Wound Up Fund");
    expect(rows[0]).toHaveTextContent("Short term");
    expect(rows[0]).toHaveTextContent("4,900");
    expect(rows[0]).toHaveTextContent("20%");
  });
});
