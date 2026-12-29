import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { clearBackgroundReport, handOffReportJob, updateBackgroundReport } from "../../components/reports/backgroundReports";
import { REPORTS_COPY, REPORTS_VAULT_PATH } from "../../components/reports/reportsCopy";
import { ImportContext, ScopeContext } from "../scope/ScopeContext";
import { TopBar } from "./TopBar";
import { MiraProvider } from "../../features/mira";
import { ApiError } from "../../lib/apiClient";

vi.mock("../../features/mira/miraApi", () => ({
  getMiraStatus: () => Promise.reject(new ApiError(404, { code: "not_enabled" })),
  getBriefing: () => Promise.resolve(null),
  askMira: vi.fn(),
  getReceipt: vi.fn(),
  saveReceiptPdf: vi.fn(),
  sendTurnFeedback: vi.fn(),
}));

afterEach(() => {
  cleanup();
  clearBackgroundReport();
});
vi.mock("../../features/notifications/useNotifications", () => ({ useNotifications: () => ({
  items: [], unread: 3, status: "ready", markRead: vi.fn(), markAllRead: vi.fn(), reload: vi.fn(),
}) }));
vi.mock("../../features/auth/AuthContext", () => ({ useAuth: () => ({ me: null }), useOptionalAuth: () => ({ me: null }) }));

function mount(path = "/home") {
  const openImport = vi.fn();
  render(<MemoryRouter initialEntries={[path]}><ScopeContext.Provider value={{ viewMode: "aggregate", memberId: null, members: [{ id: "a", name: "Alice" }], scopeKey: "aggregate", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() }}><ImportContext.Provider value={{ openImport }}><MiraProvider><TopBar /></MiraProvider></ImportContext.Provider></ScopeContext.Provider></MemoryRouter>);
  return openImport;
}

// DOM order helper: true when `a` comes before `b` in the document.
function before(a: HTMLElement, b: HTMLElement) {
  return Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
}

it("shows the frame controls without an avatar and calls openImport", () => {
  const openImport = mount();
  expect(screen.getByRole("combobox", { name: "Portfolio scope" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Toggle theme" })).toBeInTheDocument();
  expect(screen.queryByRole("img")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("link", { name: "Mutual fund statement" }));
  expect(openImport).toHaveBeenCalledWith(undefined);
});

it("TopBar has no search input and its Ask Mira button still opens the Mira dialog", async () => {
  mount();
  expect(screen.queryByPlaceholderText("Search")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /Ask Mira/ }));
  expect(await screen.findByRole("status")).toHaveTextContent("Mira is coming soon. Your portfolio assistant will be here to help.");
});

it("the Ask Mira pill carries its hint line and a spark mark", () => {
  mount();
  const pill = screen.getByRole("button", { name: /Ask Mira/ });
  expect(pill).toHaveTextContent("Ask Mira");
  expect(pill).toHaveTextContent("Ask anything about your funds…");
  expect(pill.querySelector("[data-testid='mira-spark']")).not.toBeNull();
});

it("TopBar control order: Ask Mira left; selector, Add data, bell, divider, theme right", () => {
  mount();
  const mira = screen.getByRole("button", { name: /Ask Mira/ });
  const selector = screen.getByRole("combobox", { name: "Portfolio scope" });
  const add = screen.getByText("+ Add data");
  const divider = screen.getByRole("separator");
  const theme = screen.getByRole("button", { name: "Toggle theme" });
  expect(divider).toHaveAttribute("aria-orientation", "vertical");
  expect(before(mira, selector)).toBe(true);
  expect(before(selector, add)).toBe(true);
  const bell = screen.getByTestId("mf-nt-bell");
  expect(screen.getByTestId("mf-nt-bell-count")).toHaveTextContent(/^3$/);
  expect(before(add, bell)).toBe(true);
  expect(before(bell, divider)).toBe(true);
  expect(before(divider, theme)).toBe(true);
});

it("no-selector pages omit the selector without moving the rest", () => {
  mount("/help");
  expect(screen.queryByRole("combobox", { name: "Portfolio scope" })).not.toBeInTheDocument();
  const mira = screen.getByRole("button", { name: /Ask Mira/ });
  const add = screen.getByText("+ Add data");
  const divider = screen.getByRole("separator");
  const theme = screen.getByRole("button", { name: "Toggle theme" });
  expect(before(mira, add)).toBe(true);
  const bell = screen.getByTestId("mf-nt-bell");
  expect(screen.getByTestId("mf-nt-bell-count")).toHaveTextContent(/^3$/);
  expect(before(add, bell)).toBe(true);
  expect(before(bell, divider)).toBe(true);
  expect(before(divider, theme)).toBe(true);
});

it("the bar uses only shell tokens: no hex colour in its markup", () => {
  mount();
  expect(document.body.innerHTML).not.toMatch(/#[0-9a-fA-F]{3,6}\b/);
});

it("the Export PDF button is first in the right-hand group, before the family selector", () => {
  mount();
  const mira = screen.getByRole("button", { name: /Ask Mira/ });
  const exportBtn = screen.getByRole("button", { name: "Export PDF" });
  const selector = screen.getByRole("combobox", { name: "Portfolio scope" });
  expect(before(mira, exportBtn)).toBe(true);
  expect(before(exportBtn, selector)).toBe(true);
});

it("it renders with hasData from useHasFunds (unknown shows it enabled)", () => {
  mount();
  const exportBtn = screen.getByRole("button", { name: "Export PDF" });
  expect(exportBtn).not.toHaveAttribute("aria-disabled", "true");
});

it("the wired ExportHost opens choose from the existing top-bar position", () => {
  mount(); fireEvent.click(screen.getByRole("button", { name: "Export PDF" })); expect(screen.getByRole("dialog", { name: "Export a PDF report" })).toBeInTheDocument();
});


import { openNote } from "../../lib/journal/noteIntent";
vi.mock("../../lib/journal/noteIntent", async importOriginal => ({ ...await importOriginal<typeof import("../../lib/journal/noteIntent")>(), openNote: vi.fn() }));
it("Journal wiring: New note follows the notification bell and opens a family draft", () => {
  mount();
  const button = screen.getByTestId("mf-02-topbar-note");
  expect(button).toHaveAccessibleName("New note");
  expect(before(screen.getByTestId("mf-nt-bell"), button)).toBe(true);
  fireEvent.click(button);
  expect(openNote).toHaveBeenLastCalledWith({ source: "topbar", links: [] });
});
it("Journal wiring: New note prefills the selected member", () => {
  render(<MemoryRouter><ScopeContext.Provider value={{ viewMode: "member", memberId: "a", members: [{ id: "a", name: "Alice" }], scopeKey: "member:a", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() }}><ImportContext.Provider value={{ openImport: vi.fn() }}><TopBar /></ImportContext.Provider></ScopeContext.Provider></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "New note" }));
  expect(openNote).toHaveBeenLastCalledWith({ source: "topbar", links: [{ kind: "member", targetId: "a", label: "Alice" }] });
});

function LocationProbe() {
  const location = useLocation();
  return <output data-testid="topbar-location">{location.pathname + location.search}</output>;
}

it("chip_not_rendered_when_no_background_job", () => {
  mount();
  expect(screen.queryByTestId("qf-rp-bg-chip")).toBeNull();
});

it("chip_shows_percent_while_running", () => {
  handOffReportJob({ job_id: "j-1", status: "preparing", kind: "tax" }, 62);
  mount();
  expect(screen.getByTestId("qf-rp-bg-chip")).toHaveTextContent("Preparing your report... 62%");
});

it("chip_becomes_ready_link_and_opens_report", () => {
  const downloadAgain = vi.fn();
  handOffReportJob({ job_id: "j-2", status: "preparing", kind: "tax" }, 50);
  updateBackgroundReport({ stage: "saved", percent: 100, downloadAgain });
  render(
    <MemoryRouter initialEntries={["/home"]}>
      <ScopeContext.Provider value={{ viewMode: "aggregate", memberId: null, members: [{ id: "a", name: "Alice" }], scopeKey: "aggregate", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() }}>
        <ImportContext.Provider value={{ openImport: vi.fn() }}>
          <TopBar />
          <LocationProbe />
        </ImportContext.Provider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
  const chip = screen.getByTestId("qf-rp-bg-chip");
  expect(chip).toHaveTextContent("Your report is ready.");
  fireEvent.click(within(chip).getByRole("button", { name: "Open" }));
  expect(downloadAgain).toHaveBeenCalledOnce();
  expect(screen.getByTestId("topbar-location")).toHaveTextContent(REPORTS_VAULT_PATH);
  expect(screen.queryByTestId("qf-rp-bg-chip")).toBeNull();
});

it("failed_job_shows_existing_failure_copy", () => {
  handOffReportJob({ job_id: "j-3", status: "preparing", kind: "tax" }, 40);
  updateBackgroundReport({ stage: "failed" });
  mount();
  expect(screen.getByTestId("qf-rp-bg-chip")).toHaveTextContent(REPORTS_COPY.failed);
});
