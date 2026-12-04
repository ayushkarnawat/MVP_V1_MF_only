import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { UsersPage } from "./UsersPage";
import { accountMockup, usersOwner, usersSupport } from "./fixtures";
import { usersCopy as copy } from "./usersCopy";
import { searchUsers, userAction, addNote, requestBreakglass, approveBreakglass, openBreakglass } from "./usersApi";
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
  await waitFor(() => expect(writes).toHaveLength(1)); expect(writes[0].body).toEqual({ reason: "Support ticket checked" });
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
