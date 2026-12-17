import { act, cleanup, render } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import * as mfApi from "@/features/mutual-funds/api";
import { PrintHoldingsProvider } from "@/features/mutual-funds/data/useMfDashboard";
import { TestScopeProvider } from "@/shell/testing";
import { FamilySectionPrint, MutualFundsSectionPrint } from "./groups/overview/OverviewSections";
import { ReturnsSectionPrint } from "./groups/performance/PerformanceSections";
import { PrintReadyGate } from "./PrintReadyGate";
import { usePrintSettled } from "./usePrintSettled";

function Settler({ id, ready }: { id: string; ready: boolean }) {
  usePrintSettled(id, ready);
  return null;
}

beforeEach(() => {
  vi.useFakeTimers();
  delete document.documentElement.dataset.printReady;
  delete document.documentElement.dataset.printError;
  delete document.documentElement.dataset.printPending;
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

it("gate_sets_pending_ids_when_timeout_fires", () => {
  render(
    <PrintReadyGate sectionIds={["sec-a", "sec-b", "sec-c"]} enabled>
      <Settler id="sec-a" ready />
      <Settler id="sec-b" ready={false} />
      <Settler id="sec-c" ready={false} />
    </PrintReadyGate>,
  );
  act(() => {
    vi.advanceTimersByTime(60_000);
  });
  expect(document.documentElement.dataset.printError).toBe("true");
  expect(document.documentElement.dataset.printPending).toBe("sec-b,sec-c");
});

it("gate_clears_pending_when_all_sections_settle", async () => {
  vi.useRealTimers();
  const view = render(
    <PrintReadyGate sectionIds={["sec-a", "sec-b"]} enabled>
      <Settler id="sec-a" ready />
      <Settler id="sec-b" ready={false} />
    </PrintReadyGate>,
  );
  document.documentElement.dataset.printPending = "sec-b";
  view.rerender(
    <PrintReadyGate sectionIds={["sec-a", "sec-b"]} enabled>
      <Settler id="sec-a" ready />
      <Settler id="sec-b" ready />
    </PrintReadyGate>,
  );
  await vi.waitFor(() => {
    expect(document.documentElement.dataset.printReady).toBe("true");
  });
  expect(document.documentElement.dataset.printPending).toBeUndefined();
});

it("holdings_requested_once_for_all_print_sections", async () => {
  vi.useRealTimers();
  const spy = vi.spyOn(mfApi, "getHoldingsBundle").mockResolvedValue({
    consolidated: [],
    holdings: [],
    members: [],
    notCounted: [],
    xirr: { lifetime: null, current: null, disclaimers: { lifetime: null, current: null } },
    realized: null,
  });

  render(
    <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: [{ id: "a", name: "Alice" }] }}>
      <PrintHoldingsProvider>
        <PrintReadyGate sectionIds={["overview-mutual-funds", "overview-family-members", "performance-returns"]} enabled>
          <MutualFundsSectionPrint />
          <FamilySectionPrint />
          <ReturnsSectionPrint />
        </PrintReadyGate>
      </PrintHoldingsProvider>
    </TestScopeProvider>,
  );

  await vi.waitFor(() => {
    expect(spy).toHaveBeenCalledTimes(1);
  });
});
