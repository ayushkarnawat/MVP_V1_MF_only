import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { ScopeContext } from "../scope/ScopeContext";
import type { ScopeValue } from "../scope/scopeTypes";
import { FamilySelector } from "./FamilySelector";
import { useFreshness } from "@/lib/freshness/useFreshness";
import { fxAllCurrent, fxAshaFiftySeven } from "@/lib/freshness/fixtures";
vi.mock("@/lib/freshness/useFreshness");
beforeEach(() => vi.mocked(useFreshness).mockReturnValue({ data: fxAllCurrent, status: "ready", reload: vi.fn() }));

function mount(path = "/home", overrides: Partial<ScopeValue> = {}) {
  const scope: ScopeValue = { viewMode: "aggregate", memberId: null, members: [{ id: "a", name: "Alice" }, { id: "b", name: "Bob" }],
    scopeKey: "aggregate", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn(), ...overrides };
  render(<MemoryRouter initialEntries={[path]}><ScopeContext.Provider value={scope}><FamilySelector /></ScopeContext.Provider></MemoryRouter>);
  return scope;
}

it("lists Family Combined first, then the members, and selects a member", async () => {
  const scope = mount();
  fireEvent.keyDown(screen.getByRole("combobox", { name: "Portfolio scope" }), { key: "ArrowDown" });
  const options = await screen.findAllByRole("option");
  expect(options.map(option => option.textContent)).toEqual(["Family Combined", "Alice", "Bob"]);
  fireEvent.click(screen.getByRole("option", { name: "Bob" }));
  expect(scope.setMember).toHaveBeenCalledWith("b");
});

it("selects Family Combined from a member view", async () => {
  const scope = mount("/home", { viewMode: "member", memberId: "a" });
  fireEvent.keyDown(screen.getByRole("combobox"), { key: "ArrowDown" });
  fireEvent.click(await screen.findByRole("option", { name: "Family Combined" }));
  expect(scope.setAggregate).toHaveBeenCalledOnce();
});

it("shows only the single member, with no aggregate option", async () => {
  mount("/home", { members: [{ id: "a", name: "Alice" }], viewMode: "member", memberId: "a" });
  expect(screen.getByRole("combobox")).toHaveTextContent("Alice");
  fireEvent.keyDown(screen.getByRole("combobox"), { key: "ArrowDown" });
  expect((await screen.findAllByRole("option")).map(option => option.textContent)).toEqual(["Alice"]);
});

it.each(["/profile", "/planning", "/import"])("hides on scope-none route %s", path => {
  mount(path);
  expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
});

const freshnessMembers = fxAllCurrent.rows.map(row => ({ id: row.member_id, name: row.name }));
it("shows due and outdated member lines and dots in the selector", async () => {
  vi.mocked(useFreshness).mockReturnValue({ data: fxAshaFiftySeven, status: "ready", reload: vi.fn() });
  mount("/home", { members: freshnessMembers });
  fireEvent.keyDown(screen.getByRole("combobox"), { key: "ArrowDown" });
  const priya = await screen.findByRole("option", { name: /Priya/ });
  const asha = screen.getByRole("option", { name: /Asha/ });
  expect(priya).toHaveTextContent("Due soon · up to 24 Oct");
  expect(asha).toHaveTextContent("57 days old · up to 30 Sep");
  expect(priya.querySelector('[data-testid="mf-fr-dot-priya"]')).not.toBeNull();
  expect(asha.querySelector('[data-testid="mf-fr-dot-asha"]')).not.toBeNull();
});
it.each([
  ["aggregate", null, true], ["member", "asha", true], ["member", "rahul", false], ["member", "priya", false],
] as const)("warns on the trigger only for outdated data in %s/%s scope", (viewMode, memberId, warning) => {
  vi.mocked(useFreshness).mockReturnValue({ data: fxAshaFiftySeven, status: "ready", reload: vi.fn() });
  mount("/home", { members: freshnessMembers, viewMode, memberId });
  expect(screen.getByRole("combobox").querySelector('[data-testid^="mf-fr-dot-"]') !== null).toBe(warning);
});
it.each([[30, "up_to_date"], [31, "due_soon"], [35, "due_soon"], [36, "outdated"]] as const)(
  "keeps the day %s boundary at %s", async (days, status) => {
    const data = { ...fxAllCurrent, rows: [{ ...fxAllCurrent.rows[1], days, status, last_date: "2026-10-24" }] };
    vi.mocked(useFreshness).mockReturnValue({ data, status: "ready", reload: vi.fn() });
    mount("/home", { members: [{ id: "priya", name: "Priya" }], viewMode: "member", memberId: "priya" });
    const trigger = screen.getByRole("combobox");
    expect(trigger.querySelector('[data-testid^="mf-fr-dot-"]') !== null).toBe(status === "outdated");
    fireEvent.keyDown(trigger, { key: "ArrowDown" });
    const option = await screen.findByRole("option", { name: /Priya/ });
    if (status === "due_soon") expect(option).toHaveTextContent("Due soon · up to 24 Oct");
    if (status === "up_to_date") expect(option).toHaveTextContent(/^Priya$/);
    if (status === "outdated") expect(option).toHaveTextContent("36 days old · up to 24 Oct");
  },
);
it("keeps all-current member labels and trigger unchanged", async () => {
  mount("/home", { members: freshnessMembers });
  expect(screen.getByRole("combobox")).toHaveTextContent(/^Family Combined$/);
  expect(screen.queryByTestId(/^mf-fr-dot-/)).not.toBeInTheDocument();
  fireEvent.keyDown(screen.getByRole("combobox"), { key: "ArrowDown" });
  expect((await screen.findAllByRole("option")).map(option => option.textContent)).toEqual(["Family Combined", "Rahul", "Priya", "Asha"]);
  expect(screen.queryByTestId(/^mf-fr-dot-/)).not.toBeInTheDocument();
});
