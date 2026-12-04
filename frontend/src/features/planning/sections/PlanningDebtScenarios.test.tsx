import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { getScenarioResult, listScenarios } from "../api";
import { debtCrisisScenario, debtScenario } from "../fixtures/debtScenario";
import { PlanningScenarios } from "./PlanningScenarios";

vi.mock("../api", () => ({ listScenarios: vi.fn(), getScenarioResult: vi.fn() }));

beforeEach(() => {
  vi.resetAllMocks();
  const result = debtScenario();
  vi.mocked(listScenarios).mockResolvedValue([result.scenario]);
  vi.mocked(getScenarioResult).mockResolvedValue(result);
});

it.each([["+0.5%", "0.5"], ["+1%", "1"], ["+2%", "2"], ["−1%", "-1"]])("rate switch %s refetches with rate_pp on the Planning page", async (label, rate) => {
  const result = debtScenario();
  renderInShell(<PlanningScenarios selectedId={result.scenario.scenario_id}
    onSelect={vi.fn()} onImport={vi.fn()} onLearnMore={vi.fn()} />);
  const control = await screen.findByTestId("debt-scenario-rate-switch");
  for (const label of ["+0.5%", "+1%", "+2%", "−1%"]) {
    expect(within(control).getByRole("button", { name: label })).toBeInTheDocument();
  }
  if (rate === "1") {
    fireEvent.click(within(control).getByRole("button", { name: "+2%" }));
    await waitFor(() => expect(getScenarioResult).toHaveBeenLastCalledWith(
      result.scenario.scenario_id, expect.any(AbortSignal), undefined, "2",
    ));
  }
  fireEvent.click(within(control).getByRole("button", { name: label }));
  await waitFor(() => expect(getScenarioResult).toHaveBeenLastCalledWith(
    result.scenario.scenario_id, expect.any(AbortSignal), undefined, rate,
  ));
});

it("shows the debt rate and credit tables on the Planning page", async () => {
  const result = debtScenario();
  renderInShell(<PlanningScenarios selectedId={result.scenario.scenario_id}
    onSelect={vi.fn()} onImport={vi.fn()} onLearnMore={vi.fn()} />);
  const table = await screen.findByTestId("debt-scenario-rate-table");
  expect(within(table).getAllByTestId("debt-scenario-row")).toHaveLength(7);
  expect(within(table).getByTestId("debt-scenario-total")).toHaveTextContent("Your debt, total");
  expect(screen.getAllByTestId("debt-scenario-credit-row")).toHaveLength(3);
});

it("shows the crisis name and per-fund NAV basis on the Planning page", async () => {
  const result = debtCrisisScenario();
  vi.mocked(listScenarios).mockResolvedValue([result.scenario]);
  vi.mocked(getScenarioResult).mockResolvedValue(result);
  renderInShell(<PlanningScenarios selectedId={result.scenario.scenario_id}
    onSelect={vi.fn()} onImport={vi.fn()} onLearnMore={vi.fn()} />);
  const notes = await screen.findAllByTestId("debt-scenario-basis-note");
  expect(screen.getByRole("heading", { name: result.scenario.name })).toBeInTheDocument();
  expect(notes).toHaveLength(3);
  expect(notes[0]).toHaveTextContent("This fund's own NAV");
  expect(notes[2]).toHaveTextContent(result.by_fund[2].basis_label!);
});
