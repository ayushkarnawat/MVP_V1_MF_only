import { createElement, Fragment } from "react";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { invalidateApiCache } from "../../../lib/apiClient";
import wireJson from "../fixtures/taxGainsWire.json";
import { EstimateCard } from "./EstimateCard";
import { TaxTiles } from "./TaxTiles";
import { getTaxGains } from "./taxGainsApi";

describe("taxGainsWire contract", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    invalidateApiCache();
  });

  it("renders tile and estimate percentages from a backend-shaped TaxGainsOut reply", async () => {
    invalidateApiCache();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(wireJson), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );

    const data = await getTaxGains("family", "2026-27");

    render(
      createElement(
        Fragment,
        null,
        createElement(TaxTiles, { data }),
        createElement(EstimateCard, { data }),
      ),
    );

    expect(screen.getByTestId("mf-tg-tile-st")).toHaveTextContent("Equity STCG at 20%");
    expect(screen.getByTestId("mf-tg-tile-tax")).toHaveTextContent("Incl. 4% cess · indicative");
    expect(screen.getByTestId("mf-tg-estimate")).toHaveTextContent(
      "LTCG above ₹1,25,000 at 12.5%",
    );
    expect(screen.getByTestId("mf-tg-estimate")).toHaveTextContent(
      "Debt fund gains at your slab, 30%",
    );
  });
});
