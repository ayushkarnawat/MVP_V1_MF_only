import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { BreakGlassDialog } from "./BreakGlassDialog";
import { accountMockup, breakglassDialog, breakglassWaitingOwner, usersOwner, usersSupport } from "./fixtures";
import { usersCopy as copy } from "./usersCopy";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("state 13 preserves the warning, ticket, required reason and duration copy", () => {
  render(<BreakGlassDialog account={accountMockup} me={usersOwner} initialData={breakglassDialog} onClose={vi.fn()} onOpened={vi.fn()} />);
  expect(screen.getByTestId("mf-ad-users-breakglass-dialog")).toHaveAttribute("role", "dialog");
  for (const text of [copy.breakglassTitle, copy.portfolioWarning(accountMockup.email_masked), copy.reasonHint, copy.required, copy.accessLasts, copy.duration30, copy.duration120, copy.accessWarning]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  expect(screen.getByRole("textbox", { name: copy.ticket })).toHaveValue("SUP-1184"); expect(screen.getByRole("textbox", { name: copy.reason })).toBeRequired();
});
it("Open read-only view needs both the support ticket and a nonblank reason", async () => {
  const writes: { path: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify(path.endsWith("/request") ? "request-1" : { expires_at: "2026-11-30T09:42:00+05:30" })); });
  render(<BreakGlassDialog account={accountMockup} me={usersOwner} initialData={{ ...breakglassDialog, ticket: "", reason: "" }} onClose={vi.fn()} onOpened={vi.fn()} />);
  const submit = screen.getByRole("button", { name: copy.openReadOnly }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.ticket }), { target: { value: "SUP-1184" } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.reason }), { target: { value: "Check the reported total" } }); fireEvent.change(screen.getByRole("textbox", { name: copy.ticket }), { target: { value: " " } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.ticket }), { target: { value: "SUP-1184" } }); fireEvent.click(submit);
  await waitFor(() => expect(writes.some(call => call.path.endsWith("/request"))).toBe(true));
  expect(writes.find(call => call.path.endsWith("/request"))?.body).toEqual({ ticket: "SUP-1184", reason: "Check the reported total", minutes: 30 });
  for (const call of writes) expect(call.body).toEqual(expect.objectContaining({ reason: "Check the reported total" }));
});
it("Support cannot select two hours and a request waits for an Owner instead of opening", async () => {
  const paths: string[] = []; vi.stubGlobal("fetch", async (path: string) => { paths.push(path); return new Response(JSON.stringify("request-1")); });
  render(<BreakGlassDialog account={accountMockup} me={usersSupport} initialData={breakglassDialog} onClose={vi.fn()} onOpened={vi.fn()} />);
  expect(screen.queryByText(copy.duration120, { exact: true })).not.toBeInTheDocument(); fireEvent.click(screen.getByRole("button", { name: copy.openReadOnly }));
  expect(await screen.findByText(copy.NEW_waitingOwner)).toBeVisible(); expect(paths).toEqual([`/admin/api/users/${accountMockup.account_id}/breakglass/request`]);
});
it("a waiting request cannot open a portfolio before approval", () => {
  render(<BreakGlassDialog account={accountMockup} me={usersSupport} initialData={breakglassWaitingOwner} onClose={vi.fn()} onOpened={vi.fn()} />);
  expect(screen.getByText(copy.NEW_waitingOwner)).toBeVisible(); const open = screen.queryByRole("button", { name: copy.openReadOnly }); if (open) expect(open).toHaveAttribute("aria-disabled", "true");
});
