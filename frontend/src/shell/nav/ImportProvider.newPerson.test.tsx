import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createHouseholdMember } from "@/features/auth/api";
import type { HouseholdMember } from "@/features/auth/types";
import { filledDialog, members } from "@/features/profile-v2/fixtures/addMember";
import { noStatementsFresh } from "@/features/profile-v2/fixtures/noStatements";
import { FocusLayout } from "../layout/FocusLayout";
import { useImport, useScope } from "../scope/ScopeContext";
import type { ScopeMember } from "../scope/scopeTypes";
import { TestScopeProvider } from "../testing";
import ImportWrapper from "../wrappers/ImportWrapper";
import { ImportProvider } from "./ImportProvider";
import { paths } from "./paths";

vi.mock("@/features/auth/api", async () => ({
  ...await vi.importActual<typeof import("@/features/auth/api")>("@/features/auth/api"),
  createHouseholdMember: vi.fn(),
}));
vi.mock("@/features/auth/AuthContext", () => ({
  useAuth: () => ({ me: { user_id: "u-sharma", flags: { mfcentral: false } }, refreshMe: vi.fn() }),
}));
vi.mock("@/features/import/casResumeState", () => ({ clearCasResumeStep2: vi.fn() }));
vi.mock("@/features/import/ImportFlow", () => ({
  ImportFlow: ({ householdMemberId }: { householdMemberId: string }) => <output aria-label="Import member">{householdMemberId}</output>,
}));

const newMember: HouseholdMember = {
  ...noStatementsFresh.member, ...filledDialog.createdMember, relationship: "child", relationship_other_label: null,
};
const origin = "/portfolio/mutual-funds";

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  vi.mocked(createHouseholdMember).mockResolvedValue(newMember);
});

function Probe() {
  const { openImport } = useImport();
  const { members: household } = useScope();
  const location = useLocation();
  return <>
    <button type="button" onClick={() => openImport()}>+ Add data</button>
    <output aria-label="Route path">{location.pathname + location.search}</output>
    <output aria-label="Route state">{JSON.stringify(location.state)}</output>
    <output aria-label="Household members">{household.map(member => member.name).join(", ")}</output>
  </>;
}

function mount() {
  const initial: ScopeMember[] = [members[0], members[1], {
    id: noStatementsFresh.member.id, name: noStatementsFresh.member.name, profile: noStatementsFresh.member,
  }];
  function Host() {
    const [household, setHousehold] = useState(initial);
    return <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: household,
      refreshMembers: async () => {
        const fresh = [...initial, { id: newMember.id, name: newMember.name, profile: newMember }];
        setHousehold(fresh);
        return fresh;
      },
    }}><ImportProvider>
      <Probe />
      <Routes>
        <Route element={<FocusLayout />}><Route path="/import" element={<ImportWrapper />} /></Route>
        <Route path="*" element={null} />
      </Routes>
    </ImportProvider></TestScopeProvider>;
  }
  render(<MemoryRouter initialEntries={[origin]}><Host /></MemoryRouter>);
}

async function addNewPerson() {
  fireEvent.click(screen.getByRole("button", { name: "+ Add data" }));
  fireEvent.click(await screen.findByRole("button", { name: /Add a new person/ }));
  await screen.findByRole("dialog", { name: "Add family member" });
  fireEvent.change(screen.getByTestId("mf-a-name"), { target: { value: filledDialog.name } });
  const child = screen.getAllByTestId("mf-a-rel-chip").find(chip => chip.dataset.value === "child");
  if (!child) throw new Error("Missing Child chip");
  fireEvent.click(child);
  fireEvent.click(screen.getByTestId("mf-a-submit"));
  await waitFor(() => expect(screen.getByLabelText("Route path")).toHaveTextContent(paths.import(newMember.id)));
}

describe("ImportProvider: new person", () => {
  it("the_row_opens_the_dialog_in_carry_on_mode", async () => {
    mount();
    await addNewPerson();
    expect(screen.queryByTestId("mf-a-success")).not.toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(JSON.parse(screen.getByLabelText("Route state").textContent ?? "null"))
      .toEqual({ origin, newPerson: true });
  });

  it("after_add_member_the_import_route_opens_for_the_new_member_id", async () => {
    mount();
    await addNewPerson();
    expect(createHouseholdMember).toHaveBeenCalledOnce();
    expect(vi.mocked(createHouseholdMember).mock.calls[0].slice(0, 2)).toEqual(["Arjun Sharma", "child"]);
    expect(await screen.findByLabelText("Import member")).toHaveTextContent(newMember.id);
    expect(screen.getByLabelText("Household members")).toHaveTextContent("Arjun Sharma");
    expect(screen.getByTestId("mf-am-steps")).toBeInTheDocument();
  });

  it("skip_leaves_the_person_on_family_members_and_clears_the_carry_on_state", async () => {
    mount();
    await addNewPerson();
    fireEvent.click(await screen.findByTestId("mf-am-skip"));
    await waitFor(() => expect(screen.getByLabelText("Route path").textContent).not.toMatch(/^\/import(?:\?|$)/));
    expect(screen.queryByTestId("mf-am-steps")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Household members")).toHaveTextContent("Arjun Sharma");
    const state: unknown = JSON.parse(screen.getByLabelText("Route state").textContent ?? "null");
    expect(state !== null && typeof state === "object" && "newPerson" in state && state.newPerson === true).toBe(false);
    expect(createHouseholdMember).toHaveBeenCalledOnce();
  });
});
