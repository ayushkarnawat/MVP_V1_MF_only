import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { corporateComposition, corporateRisk, liquidComposition, liquidRisk } from "../fixtures/debtP3";
import { RiskMetrics } from "./RiskMetrics";

const api = vi.hoisted(() => ({ risk: vi.fn(), composition: vi.fn() }));
vi.mock("../api", () => ({ fundPageApi: api }));
afterEach(cleanup);
beforeEach(() => {
  vi.clearAllMocks();
  api.risk.mockResolvedValue(structuredClone(corporateRisk));
  api.composition.mockResolvedValue(structuredClone(corporateComposition));
});

describe("RiskMetrics debt", () => {
  // Enable after Claude regenerates liquid_risk.json with sharpe.hidden_reason = "not_meaningful_for_type".
  it.todo("hides Sharpe with the reason for a liquid fund", async () => {
    expect(liquidRisk.sharpe.hidden_reason).toBe("not_meaningful_for_type");
    api.risk.mockResolvedValue(structuredClone(liquidRisk));
    api.composition.mockResolvedValue(structuredClone(liquidComposition));
    render(<RiskMetrics schemeId={liquidRisk.scheme_id} />);
    expect(await screen.findByTestId("debt-risk-hidden-reason")).toHaveTextContent("Not meaningful for a liquid fund");
    expect(screen.queryByTestId("risk-sharpe-bar")).not.toBeInTheDocument();
  });

  it("shows duration in beta's place", async () => {
    render(<RiskMetrics schemeId={corporateRisk.scheme_id} />);
    const row = await screen.findByTestId("risk-row-modified_duration");
    expect(row).toHaveTextContent("Mod. duration");
    expect(row).toHaveTextContent("3.10");
    expect(screen.queryByTestId("risk-row-beta")).not.toBeInTheDocument();
  });

  it("shows band chips", async () => {
    // The captured risk route has null bands; vary existing fields to exercise populated bands.
    const risk = structuredClone(corporateRisk);
    risk.volatility.band = "Low";
    risk.volatility.tone = "info";
    risk.sharpe.band = "Typical";
    risk.sharpe.tone = "neu";
    api.risk.mockResolvedValue(risk);
    render(<RiskMetrics schemeId={risk.scheme_id} />);
    expect(await screen.findByRole("heading", { name: "Risk metrics" })).toBeVisible();
    expect(screen.getByTestId("risk-volatility-chip")).toHaveTextContent("Low");
    expect(screen.getByTestId("risk-sharpe-chip")).toHaveTextContent("Typical");
  });

  it("shows the rate line from the label", async () => {
    render(<RiskMetrics schemeId={corporateRisk.scheme_id} />);
    expect(await screen.findByText(`Risk-free rate: ${corporateRisk.risk_free_label}`)).toBeVisible();
  });
});
