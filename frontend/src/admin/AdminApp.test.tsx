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
// AD2-20 route contracts: isolate page mounting from each module's API tests.
vi.mock("./features/results/ResultsPage", () => ({ ResultsPage: () => <h1>ResultsPage mounted</h1> }));
vi.mock("./features/pipelines/PipelinesPage", () => ({ PipelinesPage: () => <h1>PipelinesPage mounted</h1> }));
vi.mock("./features/quality/QualityPage", () => ({ QualityPage: () => <h1>QualityPage mounted</h1> }));
vi.mock("./features/sources/SourcesPage", () => ({ SourcesPage: () => <h1>SourcesPage mounted</h1> }));
vi.mock("./features/settings/SettingsPage", () => ({ SettingsPage: () => <h1>SettingsPage mounted</h1> }));
vi.mock("./features/settings/TaxRulesPage", () => ({ TaxRulesPage: () => <h1>TaxRulesPage mounted</h1> }));
vi.mock("./features/reference/ReferencePage", () => ({ ReferencePage: () => <h1>ReferencePage mounted</h1> }));
vi.mock("./features/flags/FlagsPage", () => ({ FlagsPage: () => <h1>FlagsPage mounted</h1> }));
vi.mock("./features/users/UsersPage", () => ({ UsersPage: () => <h1>UsersPage mounted</h1> }));
vi.mock("./features/privacy/PrivacyPage", () => ({ PrivacyPage: () => <h1>PrivacyPage mounted</h1> }));
vi.mock("./features/email/EmailPage", () => ({ EmailPage: () => <h1>EmailPage mounted</h1> }));
vi.mock("./features/mf-central/MfCentralPage", () => ({ MfCentralPage: () => <h1>MfCentralPage mounted</h1> }));
vi.mock("./features/system/SystemPage", () => ({ SystemPage: () => <h1>SystemPage mounted</h1> }));
vi.mock("./features/content/ContentPage", () => ({ ContentPage: () => <h1>ContentPage mounted</h1> }));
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
it.each([
  ["/admin/results", "ResultsPage mounted"],
  ["/admin/imports", "QualityPage mounted"],
  ["/admin/sources", "SourcesPage mounted"],
  ["/admin/settings", "SettingsPage mounted"],
  ["/admin/tax-rules", "TaxRulesPage mounted"],
  ["/admin/reference", "ReferencePage mounted"],
  ["/admin/reference/escalation", "ReferencePage mounted"],
  ["/admin/reference/exit_loads", "ReferencePage mounted"],
  ["/admin/reference/tax_class_overrides", "ReferencePage mounted"],
  ["/admin/reference/sebi_registers", "ReferencePage mounted"],
  ["/admin/reference/arn_cache", "ReferencePage mounted"],
  ["/admin/flags", "FlagsPage mounted"],
  ["/admin/users", "UsersPage mounted"],
  ["/admin/users/10000000-0000-4000-8000-000000000001", "UsersPage mounted"],
  ["/admin/privacy", "PrivacyPage mounted"],
  ["/admin/email", "EmailPage mounted"],
  ["/admin/mf-central", "MfCentralPage mounted"],
  ["/admin/system", "SystemPage mounted"],
  ["/admin/content", "ContentPage mounted"],
])("mounts the built AD2 module at %s inside the shell", async (path, heading) => {
  open(path);
  const shell = await screen.findByTestId("mf-ad-shell");
  expect(await within(shell).findByRole("heading", { name: heading })).toBeVisible();
  expect(within(shell).queryByText(/not built in this branch/i)).not.toBeInTheDocument();
  expect(window.location.pathname).toBe(path);
});
it("mounts pipelines inside the shell", async () => {
  open("/admin/pipelines");
  const shell = await screen.findByTestId("mf-ad-shell");
  expect(await within(shell).findByRole("heading", { name: "PipelinesPage mounted" })).toBeVisible();
  expect(window.location.pathname).toBe("/admin/pipelines");
});
it.each(["support", "ops"] as const)("does not mount the Admins page for %s on a direct URL", async role => {
  open("/admin/admins", { ...meSupport, role });
  expect(await screen.findByText(/not allowed/i)).toBeVisible();
  expect(screen.queryByRole("heading", { name: "Admins page" })).not.toBeInTheDocument();
});
