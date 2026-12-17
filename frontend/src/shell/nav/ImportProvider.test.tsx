import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Outlet, Route, Routes, useLocation, useNavigate } from "react-router";
import { StrictMode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useEffect } from "react";
import { clearCasResumeStep2 } from "../../features/import/casResumeState";
import { FocusLayout } from "../layout/FocusLayout";
import ImportWrapper from "../wrappers/ImportWrapper";
import { TestScopeProvider } from "../testing";
import { useImport, useScope } from "../scope/ScopeContext";
import { ImportProvider } from "./ImportProvider";

vi.mock("../../features/import/casResumeState", () => ({ clearCasResumeStep2: vi.fn() }));
vi.mock("../../features/auth/AuthContext", () => ({ useAuth: () => ({ me: { user_id: "u-1" } }), useOptionalAuth: () => ({ me: { user_id: "u-1" } }) }));
const flow = vi.hoisted(() => ({ mounted: [] as string[], unmounted: [] as string[] }));
vi.mock("../../features/import/ImportFlow", () => ({ ImportFlow: ({ householdMemberId, onDone }: { householdMemberId: string; onDone: (notice?: { text: string; details?: string[] }) => void }) => {
  useEffect(() => { flow.mounted.push(householdMemberId); return () => { flow.unmounted.push(householdMemberId); }; }, [householdMemberId]);
  return <><output data-testid="flow">{householdMemberId}</output><button onClick={() => onDone({ text: "Imported", details: ["Ready"] })}>Complete import</button></>;
} }));
beforeEach(() => { vi.clearAllMocks(); flow.mounted = []; flow.unmounted = []; });

function Probe() {
  const { openImport } = useImport();
  const location = useLocation();
  return <>
    <button onClick={() => openImport()}>Generic import</button>
    <button onClick={() => openImport("b /?&")}>Explicit import</button>
    <output data-testid="probe-status">{JSON.stringify({ path: location.pathname + location.search, state: location.state })}</output>
  </>;
}

it.each([
  ["aggregate", "Generic import", "/import"],
  ["member", "Generic import", "/import?member=a"],
  ["aggregate", "Explicit import", `/import?member=${encodeURIComponent("b /?&")}`],
] as const)("opens %s scope via %s as the full import page with origin state", (viewMode, button, expectedPath) => {
  render(<MemoryRouter initialEntries={["/portfolio/mutual-funds/analytics?period=1"]}>
    <TestScopeProvider scope={{ viewMode, memberId: "a", members: [{ id: "a", name: "Alice" }] }}>
      <ImportProvider><Probe /></ImportProvider>
    </TestScopeProvider>
  </MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: button }));
  expect(JSON.parse(screen.getByTestId("probe-status").textContent!)).toEqual({
    path: expectedPath,
    state: { origin: "/portfolio/mutual-funds/analytics?period=1" },
  });
});

function ImportLocation() {
  const location = useLocation();
  const navigate = useNavigate();
  return <><output data-testid="location">{JSON.stringify({ path: location.pathname, state: location.state })}</output><button onClick={() => { void navigate(-1); }}>History back</button><Outlet /></>;
}

function mountImport({ path = "/import", origin, viewMode = "aggregate", strict = false }: { path?: string; origin?: string; viewMode?: "member" | "aggregate"; strict?: boolean } = {}) {
  const Wrap = strict ? StrictMode : ({ children }: { children: React.ReactNode }) => <>{children}</>;
  return render(<Wrap><MemoryRouter initialEntries={["/earlier", { pathname: path.split("?")[0], search: path.includes("?") ? `?${path.split("?")[1]}` : "", state: origin ? { origin } : undefined }]} initialIndex={1}>
    <TestScopeProvider scope={{ viewMode, memberId: "a", members: [{ id: "a", name: "Alice" }, { id: "b", name: "Bob" }] }}>
      <ImportProvider><Routes><Route element={<ImportLocation />}><Route element={<FocusLayout />}><Route path="/import" element={<ImportWrapper />} /></Route><Route path="*" element={<h1>Destination</h1>} /></Route></Routes></ImportProvider>
    </TestScopeProvider>
  </MemoryRouter></Wrap>);
}

function mountImportStack(entries: Array<string | { pathname: string; state?: unknown }>) {
  return render(<MemoryRouter initialEntries={entries} initialIndex={entries.length - 1}>
    <TestScopeProvider scope={{ viewMode: "aggregate", memberId: "a", members: [{ id: "a", name: "Alice" }, { id: "b", name: "Bob" }] }}>
      <ImportProvider><Routes><Route element={<ImportLocation />}><Route element={<FocusLayout />}><Route path="/import" element={<ImportWrapper />} /></Route><Route path="*" element={<h1>Destination</h1>} /></Route></Routes></ImportProvider>
    </TestScopeProvider>
  </MemoryRouter>);
}

it("the import Back link pops to the page it was opened from, so browser Back does not re-enter import", async () => {
  mountImportStack(["/earlier", "/portfolio/mutual-funds", { pathname: "/import", state: { origin: "/portfolio/mutual-funds" } }]);
  fireEvent.click(await screen.findByRole("link", { name: /Back/ }));
  await waitFor(() => expect(JSON.parse(screen.getByTestId("location").textContent!).path).toBe("/portfolio/mutual-funds"));
  fireEvent.click(screen.getByRole("button", { name: "History back" }));
  await waitFor(() => expect(JSON.parse(screen.getByTestId("location").textContent!).path).toBe("/earlier"));
});

it("the import Back link goes to the origin when there is no earlier entry to pop to (deep link)", async () => {
  mountImportStack([{ pathname: "/import", state: { origin: "/portfolio" } }]);
  fireEvent.click(await screen.findByRole("link", { name: /Back/ }));
  await waitFor(() => expect(JSON.parse(screen.getByTestId("location").textContent!).path).toBe("/portfolio"));
});

it.each([["member", "Alice"], ["aggregate", "Alice"]] as const)("ignores a ?member= id that is not in the household (%s scope)", async (viewMode, name) => {
  mountImport({ path: "/import?member=ghost", viewMode });
  await waitFor(() => expect(screen.getByTestId("flow")).toHaveTextContent("a"));
  expect(screen.getByTestId("flow")).not.toHaveTextContent("ghost");
  if (viewMode === "member") expect(screen.getByText(/Importing for/)).toHaveTextContent(name);
  expect(flow.mounted).not.toContain("ghost");
});

it("offers member choice in the focus header from aggregate scope and keys the flow by member", async () => {
  mountImport();
  const picker = await screen.findByRole("combobox", { name: "Select family member to import for" });
  expect(picker.closest("header")).not.toBeNull();
  expect(screen.getByTestId("flow")).toHaveTextContent("a");
  fireEvent.keyDown(picker, { key: "ArrowDown" });
  const bob = await screen.findByRole("option", { name: "Bob" });
  fireEvent.click(bob);
  await waitFor(() => expect(screen.getByTestId("flow")).toHaveTextContent("b"));
  expect(flow.unmounted).toContain("a");
  expect(flow.mounted).toEqual(["a", "b"]);
});

it("honours a deep-linked member over scope and shows only its chip in the header", async () => {
  mountImport({ path: "/import?member=b" });
  await waitFor(() => expect(screen.getByTestId("flow")).toHaveTextContent("b"));
  const chip = screen.getByText(/Importing for/);
  expect(chip).toHaveTextContent("Bob");
  expect(chip.closest("header")).not.toBeNull();
  expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
});

it("uses the selected member without a chooser in member mode", async () => {
  mountImport({ viewMode: "member" });
  expect(await screen.findByText(/Importing for/)).toHaveTextContent("Alice");
  expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
});

it.each(["/portfolio", "/home", undefined])("replaces import with its completion destination for origin %s and passes the notice", async origin => {
  mountImport({ path: "/import?member=b", origin });
  fireEvent.click(await screen.findByRole("button", { name: "Complete import" }));
  const destination = origin === "/portfolio" ? "/portfolio" : "/portfolio/mutual-funds";
  await waitFor(() => expect(JSON.parse(screen.getByTestId("location").textContent!)).toEqual({ path: destination, state: { importNotice: { text: "Imported", details: ["Ready"] }, importNoticeUser: "u-1" } }));
  await waitFor(() => expect(clearCasResumeStep2).toHaveBeenCalledWith("b"));
  fireEvent.click(screen.getByRole("button", { name: "History back" }));
  await waitFor(() => expect(JSON.parse(screen.getByTestId("location").textContent!).path).toBe("/earlier"));
});

it.each(["/portfolio", undefined])("returns Back to origin %s and clears resume state", async origin => {
  mountImport({ path: "/import?member=b", origin });
  const back = screen.getByRole("link", { name: "Back" });
  expect(back).toHaveAttribute("href", origin ?? "/portfolio/mutual-funds");
  fireEvent.click(back);
  await screen.findByRole("heading", { name: "Destination" });
  await waitFor(() => expect(clearCasResumeStep2).toHaveBeenCalledWith("b"));
});

it("does not clear resume state while import stays mounted under StrictMode", async () => {
  mountImport({ path: "/import?member=b", strict: true });
  await screen.findByTestId("flow");
  await new Promise(resolve => setTimeout(resolve, 20));
  expect(clearCasResumeStep2).not.toHaveBeenCalled();
});

// UI round 2, change 7: which member? pop-up before Add data in the family view.
function PickerProbe() {
  const { openImport } = useImport();
  const location = useLocation();
  const { setMember, setAggregate } = useScope();
  return <>
    <button onClick={() => openImport()}>Generic import</button>
    <button onClick={() => openImport("b")}>Explicit import</button>
    <button onClick={() => setMember("a")}>Switch to Alice</button>
    <button onClick={() => setAggregate()}>Switch to family</button>
    <output data-testid="where">{JSON.stringify({ path: location.pathname + location.search, state: location.state })}</output>
  </>;
}
const TWO = [{ id: "a", name: "Alice Rao" }, { id: "b", name: "Bob Rao" }];
function mountPicker(scope: Parameters<typeof TestScopeProvider>[0]["scope"] = { viewMode: "aggregate", memberId: null, members: TWO }) {
  return render(<MemoryRouter initialEntries={["/portfolio/mutual-funds/analytics?period=1"]}>
    <TestScopeProvider scope={scope}><ImportProvider><PickerProbe /></ImportProvider></TestScopeProvider>
  </MemoryRouter>);
}
const where = () => JSON.parse(screen.getByTestId("where").textContent!);
const HERE = { path: "/portfolio/mutual-funds/analytics?period=1", state: null };

describe("Which member? pop-up", () => {
  it("family view with two members opens the pop-up and does not navigate", () => {
    mountPicker();
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    expect(screen.getByRole("dialog", { name: "Whose data are you adding?" })).toBeInTheDocument();
    expect(where()).toEqual(HERE);
  });
  it("member view goes straight to that member", () => {
    mountPicker({ viewMode: "member", memberId: "a", members: TWO });
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    expect(screen.queryByRole("dialog", { name: "Whose data are you adding?" })).not.toBeInTheDocument();
    expect(where()).toEqual({ path: "/import?member=a", state: { origin: "/portfolio/mutual-funds/analytics?period=1" } });
  });
  it("an explicit member id goes straight, even in the family view", () => {
    mountPicker();
    fireEvent.click(screen.getByRole("button", { name: "Explicit import" }));
    expect(screen.queryByRole("dialog", { name: "Whose data are you adding?" })).not.toBeInTheDocument();
    expect(where()).toEqual({ path: "/import?member=b", state: { origin: "/portfolio/mutual-funds/analytics?period=1" } });
  });
  it("one member goes straight", () => {
    mountPicker({ viewMode: "aggregate", memberId: null, members: [TWO[0]] });
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    expect(screen.queryByRole("dialog", { name: "Whose data are you adding?" })).not.toBeInTheDocument();
    expect(where()).toEqual({ path: "/import", state: { origin: "/portfolio/mutual-funds/analytics?period=1" } });
  });
  it("no members goes straight", () => {
    mountPicker({ viewMode: "aggregate", memberId: null, members: [] });
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    expect(screen.queryByRole("dialog", { name: "Whose data are you adding?" })).not.toBeInTheDocument();
    expect(where().path).toBe("/import");
  });
  it("Continue is disabled until a member is chosen, then opens the full import page", () => {
    mountPicker();
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByRole("button", { name: "Continue" })).toBeDisabled();
    fireEvent.click(within(dialog).getByRole("radio", { name: /Bob Rao/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    expect(screen.queryByRole("dialog", { name: "Whose data are you adding?" })).not.toBeInTheDocument();
    expect(where()).toEqual({ path: "/import?member=b", state: { origin: "/portfolio/mutual-funds/analytics?period=1" } });
  });
  it("Cancel closes the pop-up and stays on the page", () => {
    mountPicker();
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(where()).toEqual(HERE);
  });
  it("changing the view closes the pop-up", () => {
    mountPicker();
    fireEvent.click(screen.getByRole("button", { name: "Generic import" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Switch to Alice", hidden: true }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(where()).toEqual(HERE);
  });
});

describe("Import full-page flow (R2-4)", () => {
  function FullPageHost() {
    const { openImport } = useImport();
    const location = useLocation();
    return (
      <Routes>
        <Route
          path="/portfolio/mutual-funds"
          element={
            <>
              <p data-testid="origin-page">Investments page</p>
              <button type="button" onClick={() => openImport()}>Open import</button>
              <output data-testid="route-now">{location.pathname + location.search}</output>
            </>
          }
        />
        <Route element={<FocusLayout />}>
          <Route
            path="/import"
            element={
              <>
                <ImportWrapper />
                <output data-testid="route-now">{location.pathname + location.search}</output>
              </>
            }
          />
        </Route>
      </Routes>
    );
  }

  it("chooser_is_a_popup_over_the_current_page", () => {
    render(
      <MemoryRouter initialEntries={["/portfolio/mutual-funds?tab=overview"]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open import" }));
    expect(screen.getByRole("dialog", { name: "Whose data are you adding?" })).toBeInTheDocument();
    expect(screen.getByTestId("origin-page")).toBeInTheDocument();
    expect(screen.getByTestId("route-now")).toHaveTextContent("/portfolio/mutual-funds?tab=overview");
  });

  it("continue_navigates_to_the_full_import_page_for_the_member", async () => {
    render(
      <MemoryRouter initialEntries={["/portfolio/mutual-funds"]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open import" }));
    const dialog = screen.getByRole("dialog", { name: "Whose data are you adding?" });
    fireEvent.click(within(dialog).getByRole("radio", { name: /Bob Rao/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    expect(await screen.findByTestId("flow")).toHaveTextContent("b");
    expect(screen.getByTestId("route-now")).toHaveTextContent("/import?member=b");
  });

  it("back_returns_to_the_origin_page", async () => {
    render(
      <MemoryRouter initialEntries={["/portfolio/mutual-funds"]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open import" }));
    const dialog = screen.getByRole("dialog", { name: "Whose data are you adding?" });
    fireEvent.click(within(dialog).getByRole("radio", { name: /Bob Rao/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    await screen.findByTestId("flow");
    fireEvent.click(screen.getByRole("link", { name: "Back" }));
    await waitFor(() => expect(screen.getByTestId("origin-page")).toBeInTheDocument());
    expect(screen.getByTestId("route-now")).toHaveTextContent("/portfolio/mutual-funds");
  });

  it("refresh_on_the_import_page_keeps_it", async () => {
    const view = render(
      <MemoryRouter initialEntries={["/portfolio/mutual-funds"]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open import" }));
    const dialog = screen.getByRole("dialog", { name: "Whose data are you adding?" });
    fireEvent.click(within(dialog).getByRole("radio", { name: /Bob Rao/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    await screen.findByTestId("flow");
    const urlAfterContinue = screen.getByTestId("route-now").textContent!;
    expect(urlAfterContinue).toBe("/import?member=b");
    view.unmount();
    render(
      <MemoryRouter initialEntries={[urlAfterContinue]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    expect(await screen.findByTestId("flow")).toHaveTextContent("b");
    expect(screen.getByTestId("route-now")).toHaveTextContent("/import?member=b");
  });

  it("add_investment_two_steps_unchanged_then_full_page", async () => {
    render(
      <MemoryRouter initialEntries={["/portfolio/mutual-funds"]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open import" }));
    const dialog = screen.getByRole("dialog", { name: "Whose data are you adding?" });
    fireEvent.click(within(dialog).getByRole("radio", { name: /Alice Rao/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    expect(await screen.findByTestId("flow")).toHaveTextContent("a");
    expect(screen.getByTestId("route-now")).toHaveTextContent("/import?member=a");
  });

  it("closing_the_chooser_leaves_the_page_untouched", () => {
    render(
      <MemoryRouter initialEntries={["/portfolio/mutual-funds"]}>
        <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: TWO }}>
          <ImportProvider><FullPageHost /></ImportProvider>
        </TestScopeProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Open import" }));
    const dialog = screen.getByRole("dialog", { name: "Whose data are you adding?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByTestId("origin-page")).toBeInTheDocument();
    expect(screen.getByTestId("route-now")).toHaveTextContent("/portfolio/mutual-funds");
  });
});
