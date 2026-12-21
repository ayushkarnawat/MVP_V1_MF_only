import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router";
import { AdminsPage } from "./AdminsPage";
import { adminsCopy as copy } from "./adminsCopy";
import { adminsList, adminsLastOwner, adminsOwner, inviteDraft } from "./fixtures";
import { fetchAdmins, inviteAdmin, changeRole, deactivate, resetSecondFactor, endSession } from "./adminsApi";
import type { AdminListRow, AdminMe } from "../../lib/adminTypes";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data = adminsList, me = adminsOwner) {
  return render(<MemoryRouter initialEntries={["/admin/admins"]}><Routes>
    <Route path="/admin/admins" element={<AdminsPage initialData={data} me={me} />} />
  </Routes></MemoryRouter>);
}
function row(name: string) {
  const found = screen.getAllByTestId("mf-ad-admins-row").find(node => within(node).queryByText(name, { exact: true }));
  if (!found) throw new Error(`Missing admin ${name}`);
  return found;
}
function lastDialog() {
  const dialogs = screen.getAllByRole("dialog");
  return dialogs[dialogs.length - 1];
}
function open(action: string) {
  if (action === "invite") { fireEvent.click(screen.getByTestId("mf-ad-admins-invite")); return; }
  const target = row("N. R.");
  if (action === "session") {
    fireEvent.click(within(within(target).getByTestId("mf-ad-admins-sessions")).getByRole("button", { name: copy.NEW_viewSessions }));
    fireEvent.click(screen.getByRole("button", { name: copy.NEW_endSession }));
  } else fireEvent.click(within(target).getByTestId(`mf-ad-admins-${action}`));
}
function fillAction(action: string) {
  if (action === "invite") {
    fireEvent.change(screen.getByLabelText(copy.NEW_name), { target: { value: inviteDraft.name } });
    fireEvent.change(screen.getByLabelText(copy.NEW_email), { target: { value: inviteDraft.email } });
  }
  if (action === "invite" || action === "role") fireEvent.change(screen.getByRole("combobox", { name: copy.NEW_role }), { target: { value: "reviewer" } });
}
it("lists name, role chip, status, last sign-in and sessions with masked addresses", () => {
  show();
  expect(screen.getByRole("heading", { name: copy.NEW_title })).toBeVisible();
  expect(screen.getByText(copy.NEW_subtitle, { exact: true })).toBeVisible();
  const table = screen.getByTestId("mf-ad-admins-table");
  for (const name of copy.NEW_headers) expect(within(table).getByRole("columnheader", { name })).toBeVisible();
  expect(screen.getAllByTestId("mf-ad-admins-row")).toHaveLength(5);
  [
    ["Ayush K.", "Owner", "Active", "30 Nov 09:04"],
    ["N. R.", "Ops", "Active", "30 Nov 08:30"],
    ["S. M.", "Support", "Active", "29 Nov 11:15"],
    ["Beacon R.", "Reviewer", "Invited", copy.NEW_neverSignedIn],
    ["Crest P.", "Ops", "Deactivated", "10 Nov 08:00"],
  ].forEach(cells => cells.forEach(text => expect(within(row(cells[0])).getByText(text, { exact: true })).toBeVisible()));
  fireEvent.click(within(within(row("N. R.")).getByTestId("mf-ad-admins-sessions")).getByRole("button", { name: copy.NEW_viewSessions }));
  const dialog = screen.getByRole("dialog");
  for (const text of [copy.NEW_started, copy.NEW_lastSeen, copy.NEW_address, "30 Nov 08:30", "30 Nov 09:10", "49.36.•.•"]) expect(within(dialog).getByText(text, { exact: true })).toBeVisible();
});
it.each(["invite", "role", "deactivate", "reset", "session"])("%s asks for a reason and refuses an empty one", async action => {
  const writes: string[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (init?.method && init.method !== "GET") writes.push(path);
    return new Response(JSON.stringify(adminsList));
  });
  show(); open(action); fillAction(action);
  const reason = screen.getByTestId("mf-ad-admins-reason");
  expect(reason).toBeRequired();
  for (const value of ["", "   "]) {
    await act(async () => {
      fireEvent.change(reason, { target: { value } });
      fireEvent.click(within(lastDialog()).getByRole("button", { name: action === "invite" ? copy.NEW_sendInvite : copy.NEW_confirm }));
    });
  }
  expect(writes).toEqual([]);
  expect(reason).toBeVisible();
});
it.each(["invite", "role", "deactivate", "reset", "session"])("%s sends the reason and updates the table", async action => {
  let data: AdminListRow[] = [...adminsList];
  const writes: { path: string; method: string; body: Record<string, unknown> }[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!init?.method || init.method === "GET") return new Response(JSON.stringify(data));
    const body = JSON.parse(String(init.body)) as Record<string, unknown>;
    writes.push({ path, method: init.method, body });
    if (action === "invite") data = [...data, { id: "admin-delta", name: inviteDraft.name, email: inviteDraft.email, role: inviteDraft.role, status: "invited", last_sign_in_at: null, sessions: [] }];
    else data = data.map(admin => admin.id !== "admin-ops" ? admin : {
      ...admin,
      role: action === "role" ? "reviewer" : admin.role,
      status: action === "deactivate" ? "deactivated" : action === "reset" ? "invited" : admin.status,
      sessions: action === "session" || action === "deactivate" || action === "reset" ? [] : admin.sessions,
    });
    return new Response(null, { status: 204 });
  });
  show(); open(action); fillAction(action);
  fireEvent.change(screen.getByTestId("mf-ad-admins-reason"), { target: { value: inviteDraft.reason } });
  fireEvent.click(within(lastDialog()).getByRole("button", { name: action === "invite" ? copy.NEW_sendInvite : copy.NEW_confirm }));
  const paths: Record<string, string> = { invite: "/admin/api/admins", role: "/admin/api/admins/admin-ops/role", deactivate: "/admin/api/admins/admin-ops/deactivate", reset: "/admin/api/admins/admin-ops/reset-second-factor", session: "/admin/api/admins/sessions/session-ops" };
  await waitFor(() => expect(writes).toHaveLength(1));
  expect(writes[0].path).toBe(paths[action]);
  expect(writes[0].method).toBe(action === "session" ? "DELETE" : "POST");
  expect(writes[0].body.reason).toBe(inviteDraft.reason);
  if (action === "invite") expect(await screen.findByText(inviteDraft.name, { exact: true })).toBeVisible();
  else if (action === "role") await waitFor(() => expect(within(row("N. R.")).getByText(copy.NEW_reviewer, { exact: true })).toBeVisible());
  else if (action === "session") await waitFor(() => expect(within(row("N. R.")).getByTestId("mf-ad-admins-sessions")).toHaveTextContent(copy.NEW_noSessions));
  else await waitFor(() => expect(within(row("N. R.")).getByText(action === "reset" ? copy.NEW_invited : copy.NEW_deactivated, { exact: true })).toBeVisible());
});
it("the last Owner row shows no demote or deactivate control", () => {
  show(adminsLastOwner);
  const owner = row("Ayush K.");
  expect(within(owner).queryByTestId("mf-ad-admins-role")).not.toBeInTheDocument();
  expect(within(owner).queryByTestId("mf-ad-admins-deactivate")).not.toBeInTheDocument();
  expect(within(owner).getByText(copy.NEW_lastOwner, { exact: true })).toBeVisible();
});
it("your own row has no role control", () => {
  const data: AdminListRow[] = [...adminsList, { ...adminsList[4], id: "admin-second-owner", name: "Alpha R.", email: "owner-two@example.test", role: "owner", status: "active" }];
  show(data);
  expect(within(row("Ayush K.")).queryByTestId("mf-ad-admins-role")).not.toBeInTheDocument();
  expect(within(row("N. R.")).getByTestId("mf-ad-admins-role")).toBeVisible();
});
it("invite shows the sentence that Owners are emailed", () => {
  show(); open("invite");
  expect(within(screen.getByRole("dialog")).getByText(copy.NEW_ownerEmailNotice, { exact: true })).toBeVisible();
});
it.each(["support", "ops"] as const)("%s never sees this screen through its route", async role => {
  let reads = 0;
  vi.stubGlobal("fetch", async () => { reads++; return new Response(JSON.stringify(adminsList)); });
  const me: AdminMe = { ...adminsOwner, role, permissions: ["today.view", "jobs.view", "users.support"] };
  show(adminsList, me);
  expect(screen.queryByTestId("mf-ad-admins-table")).not.toBeInTheDocument();
  expect(screen.queryByTestId("mf-ad-admins-invite")).not.toBeInTheDocument();
  expect(screen.getByRole("alert")).toHaveTextContent(copy.NEW_noAccess);
  await waitFor(() => expect(reads).toBe(0));
});
it("failed changes keep the reason in the dialog and show a plain error", async () => {
  vi.stubGlobal("fetch", async () => new Response(null, { status: 500 }));
  show(); open("deactivate");
  fireEvent.change(screen.getByTestId("mf-ad-admins-reason"), { target: { value: inviteDraft.reason } });
  fireEvent.click(within(lastDialog()).getByRole("button", { name: copy.NEW_confirm }));
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.NEW_changeFailed);
  expect(screen.getByTestId("mf-ad-admins-reason")).toHaveValue(inviteDraft.reason);
});
it("shows the empty state", () => {
  show([]);
  expect(screen.getByText(copy.NEW_empty, { exact: true })).toBeVisible();
  expect(screen.queryAllByTestId("mf-ad-admins-row")).toHaveLength(0);
});
it("admins API sends the planned routes, bodies and session reason", async () => {
  const writes: { path: string; method: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!init?.method || init.method === "GET") {
      expect(path).toBe("/admin/api/admins");
      return new Response(JSON.stringify(adminsList));
    }
    writes.push({ path, method: init.method, body: JSON.parse(String(init.body)) });
    return new Response(null, { status: 204 });
  });
  await expect(fetchAdmins()).resolves.toEqual(adminsList);
  await inviteAdmin(inviteDraft);
  await changeRole("admin-ops", "reviewer", inviteDraft.reason);
  await deactivate("admin-ops", inviteDraft.reason);
  await resetSecondFactor("admin-ops", inviteDraft.reason);
  await endSession("session-ops", inviteDraft.reason);
  expect(writes).toEqual([
    { path: "/admin/api/admins", method: "POST", body: inviteDraft },
    { path: "/admin/api/admins/admin-ops/role", method: "POST", body: { role: "reviewer", reason: inviteDraft.reason } },
    { path: "/admin/api/admins/admin-ops/deactivate", method: "POST", body: { reason: inviteDraft.reason } },
    { path: "/admin/api/admins/admin-ops/reset-second-factor", method: "POST", body: { reason: inviteDraft.reason } },
    { path: "/admin/api/admins/sessions/session-ops", method: "DELETE", body: { reason: inviteDraft.reason } },
  ]);
});
it("API helpers refuse blank reasons before sending a write", async () => {
  let writes = 0;
  vi.stubGlobal("fetch", async () => { writes++; return new Response(null, { status: 204 }); });
  await expect(inviteAdmin({ ...inviteDraft, reason: " " })).rejects.toThrow(copy.NEW_reasonRequired);
  await expect(changeRole("admin-ops", "reviewer", " ")).rejects.toThrow(copy.NEW_reasonRequired);
  await expect(deactivate("admin-ops", " ")).rejects.toThrow(copy.NEW_reasonRequired);
  await expect(resetSecondFactor("admin-ops", " ")).rejects.toThrow(copy.NEW_reasonRequired);
  await expect(endSession("session-ops", " ")).rejects.toThrow(copy.NEW_reasonRequired);
  expect(writes).toBe(0);
});
