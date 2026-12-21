import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { corporateComposition, corporateRisk, liquidComposition, liquidRisk } from "../fixtures/debtP3";
import { DEBT_RISK_COPY } from "../fundCopy";
import { RiskMetrics } from "./RiskMetrics";

const api = vi.hoisted(() => ({ risk: vi.fn(), composition: vi.fn() }));
vi.mock("../api", () => ({ fundPageApi: api }));
afterEach(cleanup);
beforeEach(() => {
  vi.clearAllMocks();
  api.risk.mockResolvedValue(structuredClone(corporateRisk));
  api.composition.mockResolvedValue(structuredClone(corporateComposition));
});

describe("RiskMetrics bands subtitle (debt)", () => {
  it("names the medium and long group for a medium_long fund", async () => {
    render(<RiskMetrics schemeId={corporateRisk.scheme_id} />);
    expect(await screen.findByTestId("risk-bands-subtitle")).toHaveTextContent(DEBT_RISK_COPY.mediumLongBands);
  });

  it("names the overnight and liquid group for a liquid fund", async () => {
    api.risk.mockResolvedValue(structuredClone(liquidRisk));
    api.composition.mockResolvedValue(structuredClone(liquidComposition));
    render(<RiskMetrics schemeId={liquidRisk.scheme_id} />);
    expect(await screen.findByTestId("risk-bands-subtitle")).toHaveTextContent(DEBT_RISK_COPY.liquidBands);
  });

  it("shows no line for a debt type the copy has no wording for", async () => {
    api.risk.mockResolvedValue({ ...structuredClone(corporateRisk), debt_type: "credit_risk" });
    render(<RiskMetrics schemeId={corporateRisk.scheme_id} />);
    await screen.findByTestId("risk-row-modified_duration");
    expect(screen.queryByTestId("risk-bands-subtitle")).toBeNull();
  });
});
