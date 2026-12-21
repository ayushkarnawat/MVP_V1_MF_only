import { afterEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import type { RateChangePP } from "@/lib/debtScenarioTypes";
import { getScenarioResult } from "./api";
import { debtScenario } from "./fixtures/debtScenario";
import type { ScenarioResult } from "./types";

const requestDebtResult: (
  scenarioId: string, signal?: AbortSignal, memberId?: string, ratePP?: RateChangePP,
) => Promise<ScenarioResult> = getScenarioResult;

afterEach(() => {
  invalidateApiCache();
  vi.unstubAllGlobals();
});

it.each<RateChangePP>(["0.5", "1", "2", "-1"])("sends rate_pp=%s and preserves member scope and the signal", async rate => {
  const result = debtScenario();
  const fetcher = vi.fn().mockResolvedValue(Response.json(result));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await requestDebtResult(result.scenario.scenario_id, signal, "fixture-member", rate)).toEqual(result);
  const [url, options] = fetcher.mock.calls[0];
  const parsed = new URL(url);
  expect(parsed.pathname).toBe(`/scenarios/${result.scenario.scenario_id}/results`);
  expect(parsed.searchParams.get("member_id")).toBe("fixture-member");
  expect(parsed.searchParams.get("rate_pp")).toBe(rate);
  expect(options.signal).toBe(signal);
});
