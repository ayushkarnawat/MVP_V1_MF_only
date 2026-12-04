import type { CompositionResponse, DebtPerformanceResponse, DebtRiskResponse } from "../types";
import corporatePerformanceWire from "./wire/corporate_performance.json";
import liquidPerformanceWire from "./wire/liquid_performance.json";
import giltPerformanceWire from "./wire/gilt_performance.json";
import corporateRiskWire from "./wire/corporate_risk.json";
import liquidRiskWire from "./wire/liquid_risk.json";
import corporateCompositionWire from "./wire/corporate_portfolio-composition.json";
import liquidCompositionWire from "./wire/liquid_portfolio-composition.json";

export const corporatePerformance = corporatePerformanceWire as DebtPerformanceResponse;
export const liquidPerformance = liquidPerformanceWire as DebtPerformanceResponse;
export const giltPerformance = giltPerformanceWire as DebtPerformanceResponse;
export const corporateRisk = corporateRiskWire as DebtRiskResponse;
export const liquidRisk = liquidRiskWire as DebtRiskResponse;
export const corporateComposition = corporateCompositionWire as CompositionResponse;
export const liquidComposition = liquidCompositionWire as CompositionResponse;
