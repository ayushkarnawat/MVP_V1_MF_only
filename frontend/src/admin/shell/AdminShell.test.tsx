import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router";
import { AdminShell } from "./AdminShell";
import { adminErrorCopy } from "./adminErrorCopy";
import { meOwner, meSupport, TODAY_NOW } from "../features/today/fixtures";
import { todayCopy as copy } from "../features/today/todayCopy";
import { fetchMe, signOut, extendSession } from "../features/today/todayApi";

afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); });
function show(me = meOwner) {
  return render(<MemoryRouter initialEntries={["/admin/jobs"]}><Routes>
    <Route element={<AdminShell initialMe={me} />}><Route path="/admin/jobs" element={<input aria-label="Draft reason" />} /></Route>
    <Route path="/admin/sign-in" element={<h1>Signed out destination</h1>} />
  </Routes></MemoryRouter>);
}
it("shows every state 2 shell string and hook", () => {
  show();
  for (const text of [copy.shellTitle, copy.environment, copy.host, copy.changeReason, copy.signOut, "Ayush K.", "Owner", "AK"]) {
    expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  }
  for (const id of ["mf-ad-shell", "mf-ad-sidebar", "mf-ad-topbar", "mf-ad-env-chip", "mf-ad-user", "mf-ad-signout"]) expect(screen.getByTestId(id)).toBeVisible();
  expect(screen.getByTestId("mf-ad-search")).toHaveAttribute("placeholder", copy.searchPlaceholder);
  expect(screen.getByTestId("mf-ad-session-left")).toHaveTextContent("Session ends in 24 min");
  expect(screen.getByTestId("mf-ad-session-left")).toHaveAttribute("role", "timer");
  expect(screen.getByRole("navigation")).toBeVisible();
  expect(screen.getAllByTestId("mf-ad-nav-item").map(node => node.textContent?.trim())).toEqual(copy.navLabels.filter(label => label !== "Data pipelines"));
});
it("highlights the current module and shows only modules the role may open", () => {
  show(meSupport);
  const links = screen.getAllByTestId("mf-ad-nav-item");
  // Owner clarification: Sources and System are visible to Support, as is Email.
  expect(links.map(link => link.getAttribute("data-module"))).toEqual(["today", "jobs", "sources", "tax-rules", "users", "privacy", "email", "system"]);
  expect(links.filter(link => link.getAttribute("aria-current") === "page")).toHaveLength(1);
  expect(within(screen.getByTestId("mf-ad-sidebar")).getByText("Jobs & schedules", { exact: true }).closest("[data-testid='mf-ad-nav-item']")).toHaveAttribute("aria-current", "page");
});
it("search box is present and opens on / except inside inputs", () => {
  show();
  const search = screen.getByTestId("mf-ad-search");
  fireEvent.keyDown(document.body, { key: "/" });
  expect(search).toHaveFocus();
  const input = screen.getByLabelText("Draft reason");
  input.focus();
  fireEvent.keyDown(input, { key: "/" });
  expect(input).toHaveFocus();
});
it("Reviewer sees neither Sources, Email, MF Central nor Content", () => {
  show({ ...meSupport, role: "reviewer", permissions: ["taxrules.approve", "refdata.taxclass"] });
  expect(screen.getAllByTestId("mf-ad-nav-item").map(link => link.getAttribute("data-module"))).toEqual(["settings", "tax-rules", "reference"]);
});
it("Sign out calls the API and returns to /admin/sign-in", async () => {
  let signedOut = false;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (path === "/admin/api/sign-out" && init?.method === "POST") { signedOut = true; return new Response(null, { status: 204 }); }
    if (path === "/admin/api/me") return new Response(JSON.stringify(meOwner));
    throw new Error("Unexpected endpoint");
  });
  show(); fireEvent.click(screen.getByTestId("mf-ad-signout"));
  expect(await screen.findByRole("heading", { name: "Signed out destination" })).toBeVisible();
  expect(signedOut).toBe(true);
});
it("the session label counts down from the server value and never calls /me more than once a minute", async () => {
  vi.useFakeTimers(); vi.setSystemTime(new Date(TODAY_NOW));
  const calls: number[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    if (path !== "/admin/api/me") throw new Error("Unexpected endpoint");
    calls.push(Date.now());
    return new Response(JSON.stringify({ ...meOwner, idle_seconds_left: 1380 }));
  });
  show();
  expect(screen.getByTestId("mf-ad-session-left")).toHaveTextContent("Session ends in 24 min");
  await act(async () => { await vi.advanceTimersByTimeAsync(59_000); });
  expect(calls.length).toBeLessThanOrEqual(1);
  await act(async () => { await vi.advanceTimersByTimeAsync(2_000); });
  expect(screen.getByTestId("mf-ad-session-left")).toHaveTextContent("Session ends in 23 min");
  expect(calls.length).toBeLessThanOrEqual(2);
  for (let index = 1; index < calls.length; index++) expect(calls[index] - calls[index - 1]).toBeGreaterThanOrEqual(60_000);
});
it("a page that crashes shows a plain message inside the shell, and another page still works", () => {
  vi.spyOn(console, "error").mockImplementation(() => {});
  function Broken(): never { throw new Error("render crash"); }
  render(<MemoryRouter initialEntries={["/admin/jobs"]}><Routes>
    <Route element={<AdminShell initialMe={meOwner} />}>
      <Route path="/admin/jobs" element={<Broken />} />
      <Route path="/admin" element={<h1>Today page</h1>} />
    </Route>
  </Routes></MemoryRouter>);
  expect(screen.getByRole("alert")).toHaveTextContent(adminErrorCopy.message);
  expect(screen.getByTestId("mf-ad-sidebar")).toBeVisible();
  const today = screen.getAllByTestId("mf-ad-nav-item").find(link => link.getAttribute("data-module") === "today");
  fireEvent.click(today as HTMLElement);
  expect(screen.getByRole("heading", { name: "Today page" })).toBeVisible();
  expect(screen.queryByText(adminErrorCopy.message)).not.toBeInTheDocument();
  vi.restoreAllMocks();
});
it("shell API helpers use the admin cookie endpoints", async () => {
  const requests: string[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    requests.push(`${init?.method ?? "GET"} ${path}`);
    return path.endsWith("/me") ? new Response(JSON.stringify(meOwner)) : new Response(null, { status: 204 });
  });
  await expect(fetchMe()).resolves.toEqual(meOwner);
  await signOut(); await extendSession();
  expect(requests).toEqual(["GET /admin/api/me", "POST /admin/api/sign-out", "POST /admin/api/session/extend"]);
});
