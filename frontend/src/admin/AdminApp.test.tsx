import type { ReactNode } from "react";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeAll, expect, it, vi } from "vitest";
import { meOwner, meSupport } from "./features/today/fixtures";

const boot = vi.hoisted(() => ({ render: vi.fn() }));
vi.mock("react-dom/client", () => ({ createRoot: () => ({ render: boot.render }) }));
vi.mock("./features/sign-in/SignInPage", () => ({ SignInPage: () => <h1>Sign-in page</h1> }));
vi.mock("./features/today/TodayPage", () => ({ TodayPage: () => <h1>Today page</h1> }));
vi.mock("./features/jobs/JobsPage", () => ({ JobsPage: () => <h1>Jobs page</h1> }));
vi.mock("./features/audit/AuditPage", () => ({ AuditPage: () => <h1>Audit page</h1> }));
vi.mock("./features/admins/AdminsPage", () => ({ AdminsPage: () => <h1>Admins page</h1> }));
let entry: ReactNode;
beforeAll(async () => {
  const root = document.createElement("div"); root.id = "root"; document.body.append(root);
  await import("./main");
  expect(boot.render).toHaveBeenCalled();
  entry = boot.render.mock.calls[0][0] as ReactNode;
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function open(path: string, me = meOwner, signedIn = true) {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.pathname : input.url;
    if (url !== "/admin/api/me") throw new Error(`Unexpected request: ${url}`);
    return new Response(JSON.stringify(signedIn ? me : { detail: "Unauthenticated" }), { status: signedIn ? 200 : 401 });
  }));
  window.history.replaceState(null, "", path);
  return render(entry);
}
it("opens sign-in outside the admin shell", async () => {
  open("/admin/sign-in", meOwner, false);
  expect(await screen.findByRole("heading", { name: "Sign-in page" })).toBeVisible();
  expect(screen.queryByTestId("mf-ad-shell")).not.toBeInTheDocument();
});
it.each(["/admin", "/admin/jobs", "/admin/admins", "/admin/results"])("redirects a signed-out deep link %s to sign-in", async path => {
  open(path, meOwner, false);
  expect(await screen.findByRole("heading", { name: "Sign-in page" })).toBeVisible();
  await waitFor(() => expect(window.location.pathname).toBe("/admin/sign-in"));
  expect(screen.queryByTestId("mf-ad-shell")).not.toBeInTheDocument();
});
it.each([["/admin", "Today page"], ["/admin/jobs", "Jobs page"], ["/admin/audit", "Audit page"], ["/admin/admins", "Admins page"]])("mounts %s inside the admin shell", async (path, heading) => {
  open(path);
  expect(await screen.findByRole("heading", { name: heading })).toBeVisible();
  expect(within(screen.getByTestId("mf-ad-shell")).getByRole("heading", { name: heading })).toBeVisible();
  expect(window.location.pathname).toBe(path);
});
it.each(["results", "pipelines", "imports", "sources", "settings", "reference", "flags", "users", "privacy", "email", "mf-central", "system", "content"])("routes unbuilt module %s to the shared placeholder inside the shell", async module => {
  open(`/admin/${module}`);
  expect(await within(await screen.findByTestId("mf-ad-shell")).findByText(/not built in this branch/i)).toBeVisible();
  expect(window.location.pathname).toBe(`/admin/${module}`);
});
it.each(["support", "ops"] as const)("does not mount the Admins page for %s on a direct URL", async role => {
  open("/admin/admins", { ...meSupport, role });
  expect(await screen.findByText(/not allowed/i)).toBeVisible();
  expect(screen.queryByRole("heading", { name: "Admins page" })).not.toBeInTheDocument();
});
