import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { debtFunds } from "../fixtures/debtFund";
import type { CompositionResponse } from "../types";
import { CreditQualityBar } from "./CreditQualityBar";
import { DebtProfileBand } from "./DebtProfileBand";
import { FundAllocation } from "./FundAllocation";
import { MaturityLadder } from "./MaturityLadder";
import { TopHoldings } from "./TopHoldings";

const emptyDebtComposition: CompositionResponse = {
  ...structuredClone(debtFunds.noFile.composition),
  debt_profile: null,
  allocation_rating: [],
  allocation_maturity: [],
  allocation_instrument: [],
  bond_top10: [],
  state_notes: [],
};

describe("Debt empty states", () => {
  it("debt_tiles_say_holdings_not_loaded_yet", () => {
    render(
      <>
        <DebtProfileBand composition={emptyDebtComposition} />
        <MaturityLadder composition={emptyDebtComposition} />
        <TopHoldings
          schemeId="debt-1"
          composition={{ status: "ready", data: emptyDebtComposition, error: null, reason: null, retry: () => {} }}
        />
      </>,
    );

    expect(screen.getAllByText("Holdings not loaded yet.")).toHaveLength(3);
  });

  it("debt_rating_says_ratings_not_provided", () => {
    render(
      <>
        <CreditQualityBar composition={emptyDebtComposition} />
        <FundAllocation
          composition={{ status: "ready", data: emptyDebtComposition, error: null, reason: null, retry: () => {} }}
          currentValue={null}
        />
      </>,
    );

    expect(screen.getAllByText("Ratings not provided.")).toHaveLength(2);
  });
});
