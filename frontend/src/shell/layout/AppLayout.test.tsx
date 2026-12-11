import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, afterEach, expect, it, vi } from "vitest";
import { buildRegistry } from "../registry/buildRegistry";
import { renderInShell } from "../testing";
import { PageLayout } from "./PageLayout";
import { PageState } from "./PageState";

import { useFreshness } from "@/lib/freshness/useFreshness";
import { fxAllCurrent, fxFlagOff } from "@/lib/freshness/fixtures";
const freshnessAuth = vi.hoisted(() => ({ me: { user_id: "freshness-user-1" } }));
vi.mock("../../features/auth/AuthContext", () => ({ useAuth: () => freshnessAuth, useOptionalAuth: () => freshnessAuth }));
vi.mock("@/lib/freshness/useFreshness");
beforeEach(() => {
  localStorage.clear();
  freshnessAuth.me = { user_id: "freshness-user-1" };
  vi.mocked(useFreshness).mockReturnValue({ data: fxAllCurrent, status: "ready", reload: vi.fn() });
});
// The Home page fetches its own data; route tests keep it out of the way like the other live screens.
vi.mock("../../features/home/HomePage", () => ({ default: () => <h1>Home</h1> }));
vi.mock("../../features/scenarios/ScenariosScreen", () => ({ ScenariosScreen: () => <h1>Planning</h1> }));

afterEach(() => vi.restoreAllMocks());

it("remembers the last app page for Back and marks the row for a trailing-slash URL", async () => {
  sessionStorage.clear();
  const routes = buildRegistry().map(route => ["planning", "portfolio"].includes(route.id) ? { ...route, status: "live" as const } : route);
  renderInShell(undefined, { path: "/planning", routes });
  expect(await screen.findByRole("heading", { name: "Planning" })).toBeInTheDocument();
  await waitFor(() => expect(sessionStorage.getItem("unifolio.shell.back")).toBe("/planning"));
  cleanup();
  renderInShell(undefined, { path: "/portfolio/", routes });
  await waitFor(() => expect(document.querySelectorAll('nav [aria-current="page"]')).toHaveLength(1));
  cleanup();
  renderInShell(undefined, { path: "/PORTFOLIO", routes });
  await waitFor(() => expect(document.querySelectorAll('nav [aria-current="page"]')).toHaveLength(1));
});

it("keeps the chrome and scrolls the page area on pathname changes", async () => {
  const scroll = vi.fn();
  const original = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "scrollTo");
  Object.defineProperty(HTMLElement.prototype, "scrollTo", { configurable: true, value: scroll });
  try {
    const routes = buildRegistry().map(route => route.id === "planning" ? { ...route, status: "live" as const } : route);
    renderInShell(undefined, { path: "/home", routes });
    expect(await screen.findByRole("heading", { name: "Home" })).toBeInTheDocument();
    const area = screen.getByRole("main");
    expect(screen.getByRole("navigation")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Ask Mira" })).toBeInTheDocument();
    scroll.mockClear();
    fireEvent.click(screen.getByRole("link", { name: "Planning" }));
    expect(await screen.findByRole("heading", { name: "Planning" })).toBeInTheDocument();
    await waitFor(() => expect(scroll).toHaveBeenCalledWith({ top: 0, left: 0 }));
    expect(scroll.mock.instances[0]).toBe(area);
    expect(document.title).toBe("Planning · Unifolio");
  } finally {
    if (original) Object.defineProperty(HTMLElement.prototype, "scrollTo", original);
    else Reflect.deleteProperty(HTMLElement.prototype, "scrollTo");
  }
});

it("renders page header, subtitle, actions, tabs and content", () => {
  renderInShell(<PageLayout title="Example" subtitle="Description" actions={<button>Action</button>} tabs={<nav aria-label="Page tabs">Tabs</nav>}><p>Content</p></PageLayout>);
  expect(screen.getByRole("heading", { name: "Example", level: 1 })).toBeInTheDocument();
  expect(screen.getByText("Description")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Action" })).toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Page tabs" })).toBeInTheDocument();
  expect(screen.getByText("Content")).toBeInTheDocument();
});

it("renders loading, empty and retryable error states", () => {
  const retry = vi.fn();
  const view = renderInShell(<PageState state="loading" />);
  expect(screen.getByRole("status")).toHaveTextContent("Loading");
  view.rerender(<PageState state="empty" message="Nothing here yet" />);
  expect(screen.getByText("Nothing here yet")).toBeInTheDocument();
  view.rerender(<PageState state="error" onRetry={retry} />);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(retry).toHaveBeenCalledOnce();
});

function mountOutdatedHome(openImport = vi.fn()) {
  vi.mocked(useFreshness).mockReturnValue({ data: fxFlagOff, status: "ready", reload: vi.fn() });
  return renderInShell(undefined, { path: "/home", openImport,
    scope: { members: fxFlagOff.rows.map(row => ({ id: row.member_id, name: row.name })) },
  });
}
it("shows the slim outdated-data bar on Home above the greeting", async () => {
  mountOutdatedHome();
  const greeting = await screen.findByRole("heading", { name: "Home" });
  const bar = screen.getByTestId("mf-fr-bar");
  expect(bar).toHaveTextContent("Priya's values may be outdated.");
  expect(bar.compareDocumentPosition(greeting) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getAllByTestId("mf-fr-bar")).toHaveLength(1);
});
it("keeps the bar dismissed for the same user within a week, then shows it again", async () => {
  let now = new Date("2026-12-02T10:00:00+05:30").getTime();
  vi.spyOn(Date, "now").mockImplementation(() => now);
  mountOutdatedHome();
  fireEvent.click(await screen.findByTestId("mf-fr-bar-dismiss"));
  expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
  cleanup();
  now += 6 * 86400000;
  mountOutdatedHome();
  await screen.findByRole("heading", { name: "Home" });
  expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
  cleanup();
  now += 86400000 + 1;
  mountOutdatedHome();
  expect(await screen.findByTestId("mf-fr-bar")).toBeInTheDocument();
});
it("does not reuse another user's dismissal", async () => {
  mountOutdatedHome();
  fireEvent.click(await screen.findByTestId("mf-fr-bar-dismiss"));
  cleanup();
  freshnessAuth.me = { user_id: "freshness-user-2" };
  mountOutdatedHome();
  expect(await screen.findByTestId("mf-fr-bar")).toBeInTheDocument();
});
it("keeps Home quiet when all data is current or only due soon", async () => {
  const data = { ...fxAllCurrent, rows: fxAllCurrent.rows.map(row => row.member_id === "priya" ? { ...row, days: 35, status: "due_soon" as const } : row) };
  for (const freshness of [fxAllCurrent, data]) {
    vi.mocked(useFreshness).mockReturnValue({ data: freshness, status: "ready", reload: vi.fn() });
    renderInShell(undefined, { path: "/home" });
    await screen.findByRole("heading", { name: "Home" });
    expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
    cleanup();
  }
});
it.each([false, true])("Update opens the import for that member with no unhandled fetch choice (mfc_live=%s)", async mfc_live => {
  const openImport = vi.fn();
  vi.mocked(useFreshness).mockReturnValue({ data: { ...fxFlagOff, mfc_live }, status: "ready", reload: vi.fn() });
  renderInShell(undefined, { path: "/home", openImport,
    scope: { members: fxFlagOff.rows.map(row => ({ id: row.member_id, name: row.name })) },
  });
  fireEvent.click(await screen.findByTestId("mf-fr-bar-link"));
  // A CAS-only route may open immediately; a route menu must forward the same member.
  const upload = screen.queryByTestId("mf-fr-menu-upload");
  if (upload) fireEvent.click(upload);
  expect(openImport).toHaveBeenCalledExactlyOnceWith("priya");
  expect(screen.queryByTestId("mf-fr-menu-mfc")).not.toBeInTheDocument();
});
