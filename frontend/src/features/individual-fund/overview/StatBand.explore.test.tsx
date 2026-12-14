import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import { fixture, IDS } from "../fixtures";
import type { SummaryResponse } from "../types";
import { StatBand } from "./StatBand";

const members = [{ id: IDS.asha, name: "ASHA RAO" }, { id: IDS.dev, name: "Dev Rao" }];
function mount(viewMode: "aggregate" | "member", mode: "portfolio" | "explore" = "portfolio") {
  const scope: ScopeValue = { members, viewMode, memberId: viewMode === "aggregate" ? IDS.asha : IDS.dev, selectedMember: members[viewMode === "aggregate" ? 0 : 1],
    scopeKey: viewMode === "aggregate" ? "aggregate" : `member:${IDS.dev}`,
    setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() };
  const summary = fixture<SummaryResponse>(viewMode === "member" ? "summary_other_member" : "summary_not_held");
  return render(<ScopeContext.Provider value={scope}><StatBand summary={summary} mode={mode} score={{ status: "unavailable", data: null, reason: "score_off", error: null, retry: vi.fn() }} /></ScopeContext.Provider>);
}
it("family_combined_never_says_not_held_by_first_member", () => {
  mount("aggregate");
  expect(screen.queryByText(/Not held by ASHA RAO/)).toBeNull();
  expect(screen.getByText(/Not held by anyone in your family/)).toBeInTheDocument();
});
it("member_scope_says_held_by_other_member", () => {
  mount("member");
  expect(screen.getByText(/Not held by Dev Rao/)).toBeInTheDocument();
  expect(screen.getByText(/Held by ASHA RAO/)).toBeInTheDocument();
});
it("explore_mode_hides_the_score_card", () => {
  mount("aggregate", "explore");
  expect(screen.queryByTestId("score-card")).toBeNull();
});
