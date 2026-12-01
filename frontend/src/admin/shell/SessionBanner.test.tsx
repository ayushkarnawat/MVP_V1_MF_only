import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router";
import { SessionBanner } from "./SessionBanner";
import { idleWarning, AUDIT_NOW } from "../features/audit/fixtures";
import { auditCopy as copy } from "../features/audit/auditCopy";
import { useDraft } from "../lib/useDraft";

afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); });
function Draft() {
  const [value, save] = useDraft("audit-reason-draft");
  return <input aria-label="Draft reason" value={value} onChange={event => save(event.target.value)} />;
}
function show(me = idleWarning) {
  return render(<MemoryRouter initialEntries={["/admin/audit"]}><Routes>
    <Route path="/admin/audit" element={<><Draft /><SessionBanner initialMe={me} nowIso={AUDIT_NOW} /></>} />
    <Route path="/admin/sign-in" element={<><h1>Signed out destination</h1><Draft /></>} />
  </Routes></MemoryRouter>);
}
it.each([120, 119])("appears at %s seconds left, names idle minutes, and Stay signed in extends and hides it", async seconds => {
  let extensions = 0;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (path === "/admin/api/session/extend" && init?.method === "POST") { extensions++; return new Response(null, { status: 204 }); }
    if (path === "/admin/api/me") return new Response(JSON.stringify({ ...idleWarning, idle_seconds_left: 1800 }));
    throw new Error("Unexpected endpoint");
  });
  show({ ...idleWarning, idle_seconds_left: seconds });
  const banner = screen.getByTestId("mf-ad-session-banner");
  expect(banner).toHaveAttribute("role", "alert");
  expect(banner).toHaveTextContent("Your session ends in 2 minutes because nothing has happened for 28 minutes. Unsaved changes are kept as a draft.");
  expect(screen.getByTestId("mf-ad-session-stay")).toHaveAccessibleName(copy.staySignedIn);
  fireEvent.click(screen.getByTestId("mf-ad-session-stay"));
  await waitFor(() => expect(screen.queryByTestId("mf-ad-session-banner")).not.toBeInTheDocument());
  expect(extensions).toBe(1);
});
it("stays hidden above the 120-second threshold", () => {
  show({ ...idleWarning, idle_seconds_left: 121 });
  expect(screen.queryByTestId("mf-ad-session-banner")).not.toBeInTheDocument();
});
it("polling /me does not count as activity", async () => {
  vi.useFakeTimers(); vi.setSystemTime(new Date(AUDIT_NOW));
  const started = Date.now();
  const requests: string[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    requests.push(`${init?.method ?? "GET"} ${path}`);
    if (path !== "/admin/api/me" || (init?.method && init.method !== "GET")) throw new Error("Polling must use only the passive endpoint");
    return new Response(JSON.stringify({ ...idleWarning, idle_seconds_left: 120 - Math.floor((Date.now() - started) / 1000) }));
  });
  show();
  await act(async () => { await vi.advanceTimersByTimeAsync(61_000); });
  expect(requests).toContain("GET /admin/api/me");
  expect(requests.every(request => request === "GET /admin/api/me")).toBe(true);
  expect(screen.getByTestId("mf-ad-session-banner")).toHaveTextContent("Your session ends in 1 minute");
});
it("when time runs out the user lands on /admin/sign-in with the draft kept", async () => {
  vi.useFakeTimers(); vi.setSystemTime(new Date(AUDIT_NOW));
  const started = Date.now();
  vi.stubGlobal("fetch", async (path: string) => {
    if (path === "/admin/api/sign-out") return new Response(null, { status: 204 });
    if (path !== "/admin/api/me") throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify({ ...idleWarning, idle_seconds_left: Math.max(0, 120 - Math.floor((Date.now() - started) / 1000)) }));
  });
  show();
  fireEvent.change(screen.getByLabelText("Draft reason"), { target: { value: "Synthetic review reason" } });
  await act(async () => { await vi.advanceTimersByTimeAsync(121_000); });
  expect(screen.getByRole("heading", { name: "Signed out destination" })).toBeVisible();
  expect(screen.getByLabelText("Draft reason")).toHaveValue("Synthetic review reason");
});
