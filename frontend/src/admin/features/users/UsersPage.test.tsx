import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { UsersPage } from "./UsersPage";
import { accountMockup, usersOwner, usersSupport } from "./fixtures";
import { usersCopy as copy } from "./usersCopy";
import { searchUsers, userAction, addNote, requestBreakglass, approveBreakglass, openBreakglass, toUsersAccount, type WireAccountView } from "./usersApi";
import wireAccountJson from "../../fixtures/wire/admin_user_account.json";
const wireAccount = wireAccountJson as WireAccountView;
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers(); });
function show(me = usersOwner) { return render(<MemoryRouter><UsersPage initialData={accountMockup} me={me} /></MemoryRouter>); }
it("state 12 shows the masked account and import problems without portfolio values", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  expect(screen.getByTestId("mf-ad-users-search")).toHaveValue("rahul.s"); expect(screen.getByText(copy.searchHint)).toBeVisible();
  const account = screen.getByTestId("mf-ad-users-account");
  for (const text of ["RS", accountMockup.email_masked, accountMockup.phone_id, "Active", ...accountMockup.facts.flat(), ...accountMockup.problems.flat()]) expect(account.parentElement).toHaveTextContent(text);
  for (const text of [copy.recentProblems, ...copy.problemHeaders, copy.breakglassExplanation]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  expect(screen.getByTestId("mf-ad-users-breakglass-open")).toHaveTextContent(copy.breakglassOpen);
  expect(screen.queryByText(/₹|XIRR/)).not.toBeInTheDocument();
});
it("PAN-shaped queries are never sent by the search UI or API", async () => {
  vi.useFakeTimers(); const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); show();
  const panShape = "Z".repeat(5) + "0".repeat(4) + "Z";
  fireEvent.change(screen.getByTestId("mf-ad-users-search"), { target: { value: panShape } });
  await act(() => vi.advanceTimersByTimeAsync(1000)); expect(fetch).not.toHaveBeenCalled();
  await expect(searchUsers(panShape.toLowerCase())).resolves.toEqual([]); expect(fetch).not.toHaveBeenCalled();
});
it.each(["Resend sign-in code", "Unlock sign-in", "Process deletion request"])("%s asks for a nonblank reason", async label => {
  const writes: { path: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show(usersSupport); const button = screen.getAllByTestId("mf-ad-users-action").find(node => node.textContent === label); expect(button).toBeDefined(); fireEvent.click(button!);
  const dialog = screen.getByRole("dialog"); const submit = within(dialog).getByRole("button", { name: copy.NEW_confirm });
  fireEvent.change(within(dialog).getByRole("textbox", { name: copy.reason }), { target: { value: "   " } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(within(dialog).getByRole("textbox", { name: copy.reason }), { target: { value: "Support ticket checked" } }); fireEvent.click(submit);
  await waitFor(() => expect(writes).toHaveLength(1)); expect(writes[0].body).toEqual(label === "Process deletion request" ? { reason: "Support ticket checked" } : { reason: "Support ticket checked", channel: "email" });
  expect(writes[0].path).toContain(`/users/${accountMockup.account_id}/`);
});
it("account actions and break-glass adapters reject a blank reason before making a request", async () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch);
  for (const action of ["resend-code", "unlock", "request-deletion", "restore-in-grace", "reissue-undo-link"] as const) await expect(userAction(accountMockup.account_id, action, " ")).rejects.toThrow("Reason required");
  await expect(addNote(accountMockup.account_id, "Synthetic support note", " ")).rejects.toThrow("Reason required");
  await expect(requestBreakglass(accountMockup.account_id, { ticket: "SUP-1184", minutes: 30, reason: " " })).rejects.toThrow("Reason required");
  await expect(approveBreakglass(accountMockup.account_id, "request-1", " ")).rejects.toThrow("Reason required"); await expect(openBreakglass(accountMockup.account_id, " ")).rejects.toThrow("Reason required"); expect(fetch).not.toHaveBeenCalled();
});
it("break-glass approval uses the account-scoped backend route", async () => {
  const fetch = vi.fn(async (_path: string, _init: RequestInit) => new Response(null, { status: 204 })); vi.stubGlobal("fetch", fetch);
  await approveBreakglass("acct-1", "request-1", "Ticket checked");
  expect(fetch.mock.calls[0][0]).toBe("/admin/api/users/acct-1/breakglass/request-1/approve");
});
it("search encodes the query and returns only masked hits", async () => {
  const fetch = vi.fn(async (_path: string, _init: RequestInit) => new Response(JSON.stringify([{ account_id: accountMockup.account_id, email_masked: accountMockup.email_masked, phone_last4: "0210", id_short: "7f3c…a91e" }]))); vi.stubGlobal("fetch", fetch);
  const hits = await searchUsers("rahul.s"); expect(hits[0].email_masked).toBe("r••••.s•••••@example.test"); expect(fetch.mock.calls[0][0]).toBe("/admin/api/search?q=rahul.s");
});
// fix/admin-rc6: the real GET /admin/api/users/{id} payload has no facts/problems/status; the page threw on `facts.map`.
it("real payload: the account page renders from the backend account view", async () => {
  const calls: { path: string; body?: unknown }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit = {}) => {
    calls.push({ path, body: init.body ? JSON.parse(String(init.body)) : undefined });
    return path.endsWith("/resend-code") ? new Response(null, { status: 204 }) : new Response(JSON.stringify(wireAccount));
  });
  render(<MemoryRouter initialEntries={[`/admin/users/${wireAccount.account_id}`]}><Routes><Route path="/admin/users/:id" element={<UsersPage me={usersOwner} />} /></Routes></MemoryRouter>);
  const account = await screen.findByTestId("mf-ad-users-account");
  expect(account).toHaveTextContent("Active");
  expect(account).toHaveTextContent(wireAccount.phone_masked);
  expect(account).toHaveTextContent(copy.accountLabels[1]);
  expect(account).toHaveTextContent(String(wireAccount.members.length));
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  fireEvent.click(within(account).getAllByTestId("mf-ad-users-action")[0]);
  const dialog = screen.getByRole("dialog");
  fireEvent.change(within(dialog).getByRole("textbox", { name: copy.reason }), { target: { value: "User asked" } });
  fireEvent.click(within(dialog).getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(calls.at(-1)).toEqual({ path: `/admin/api/users/${wireAccount.account_id}/resend-code`, body: { reason: "User asked", channel: "phone" } }));
});
it("toUsersAccount lists import errors and sign-in locks as problems", () => {
  const view = toUsersAccount({ ...wireAccount, pending_deletion: true, deletion_scheduled_at: "2026-12-20T00:00:00Z",
    imports: [{ ...wireAccount.imports[0], error_code: "wrong_password" }], guard_locks: [{ channel: "email", attempts: 5, last_at: "2026-12-04T10:00:00Z" }] });
  expect(view.status).toMatch(/^In grace until 20 Dec/);
  expect(view.problems.map((row) => row[2])).toEqual(["wrong_password", "Sign-in by email locked after 5 tries"]);
  expect(view.channel).toBe("email");
});
// fix/admin-rc7: the page explains what to type, and says so when nothing matches.
it("shows a placeholder and start text, and a clear message when no account matches", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify([])));
  render(<MemoryRouter><UsersPage me={usersOwner} /></MemoryRouter>);
  const box = screen.getByTestId("mf-ad-users-search");
  expect(box).toHaveAttribute("placeholder", copy.NEW_placeholder);
  expect(screen.getByText(copy.searchHint)).toBeVisible();
  expect(screen.getByTestId("mf-ad-users-start")).toHaveTextContent(copy.NEW_start);
  fireEvent.change(box, { target: { value: "nobody" } });
  expect(await screen.findByText(copy.NEW_noMatch("nobody"))).toBeVisible();
});
