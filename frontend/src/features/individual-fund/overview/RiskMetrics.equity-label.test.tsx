import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { IDS, fixture } from "../fixtures";
import type { RiskResponse } from "../types";
import { RiskMetrics } from "./RiskMetrics";

const api = vi.hoisted(() => ({ risk: vi.fn() }));
vi.mock("../api", () => ({ fundPageApi: api }));

beforeEach(() => vi.clearAllMocks());

describe("RiskMetrics equity keeps its own layout (G2 finding)", () => {
  it("an equity fund whose response carries a risk-free label is not drawn as a debt fund", async () => {
    // The backend sends risk_free_label on every fund; only debt funds carry modified_duration or debt_type.
    api.risk.mockResolvedValue({ ...fixture<RiskResponse>("risk_equity"), risk_free_label: "91-day T-bill, 5.62% average over the period", debt_type: null });
    render(<RiskMetrics schemeId={IDS.scheme} />);
    await screen.findByTestId("risk-row-volatility");
    expect(screen.queryByTestId("risk-row-modified_duration")).toBeNull();
    expect(screen.getByTestId("risk-row-beta")).toBeInTheDocument();
    expect(screen.queryByTestId("risk-bands-subtitle")).toBeNull();
  });
});
