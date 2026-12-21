import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { fixture } from "../fixtures";
import { debtFunds } from "../fixtures/debtFund";
import type { SummaryResponse } from "../types";
import { InvestmentDetails } from "./InvestmentDetails";

describe("InvestmentDetails debt type", () => {
  it("shows a Debt type row immediately after Category for a debt fund", () => {
    renderInShell(<InvestmentDetails summary={debtFunds.corporate.summary} />);
    const category = screen.getByText("Category").closest("li");
    expect(category).not.toBeNull();
    expect(category).toHaveTextContent("Debt Scheme - Corporate Bond Fund");
    const row = category!.nextElementSibling as HTMLElement;
    expect(within(row).getByText("Debt type")).toBeInTheDocument();
  });

  it("shows no Debt type row for an equity fund", () => {
    renderInShell(<InvestmentDetails summary={fixture<SummaryResponse>("summary_family")} />);
    expect(screen.queryByText("Debt type")).not.toBeInTheDocument();
  });
});
