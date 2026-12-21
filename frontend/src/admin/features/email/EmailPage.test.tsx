import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { EmailPage } from "./EmailPage";
import { emailMockup, emailOwner } from "./fixtures";
import { emailCopy as copy } from "./emailCopy";
import { fetchEmailTiles, fetchEmailLog, setBanner, endBanner, suppressEmail } from "./emailApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("state 17 shows four email tiles and three masked delivery-log rows verbatim", () => {
  render(<MemoryRouter><EmailPage initialData={emailMockup} me={emailOwner} /></MemoryRouter>);
  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  const tiles = screen.getAllByTestId("mf-ad-email-tile"); expect(tiles).toHaveLength(4);
  tiles.forEach((tile, i) => { for (const text of [emailMockup.tiles[i].label, emailMockup.tiles[i].value, emailMockup.tiles[i].note]) expect(tile).toHaveTextContent(text); });
  for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-email-row"); expect(rows).toHaveLength(3);
  rows.forEach((row, i) => { const data = emailMockup.rows[i]; for (const text of [data.at_label, data.to_masked, data.email_label, data.came_back, data.action_label].filter(Boolean)) expect(row).toHaveTextContent(text); });
  expect(document.body.textContent).not.toMatch(/@(?:gmail|outlook)\.com/);
});
it("email writes require a reason and read adapters return the supplied tiles and masked log", async () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch);
  await expect(setBanner({ text: "Synthetic notice", tone: "warn", starts_at: "2026-11-30T09:12:00+05:30", ends_at: "2026-12-01T09:12:00+05:30", reason: " " })).rejects.toThrow("Reason required");
  await expect(endBanner("banner-1", " ")).rejects.toThrow("Reason required"); await expect(suppressEmail("synthetic@example.test", " ")).rejects.toThrow("Reason required"); expect(fetch).not.toHaveBeenCalled();
  // Backend shapes: /email/tiles is one object of counts; /email/log rows carry a came_back boolean.
  fetch.mockImplementation(async (path: string) => new Response(JSON.stringify(path.includes("/log")
    ? [{ at: "2026-11-30T03:32:00Z", to_masked: "r•••@example.test", email_label: "Monthly reminder", came_back: true },
       { at: "2026-11-29T03:32:00Z", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: false }]
    : { sent: 8412, delivered: 8300, bounced: 37, bounced_pct: "0.4" })));
  await expect(fetchEmailTiles()).resolves.toEqual([
    { key: "sent", label: "Sent (30 days)", value: "8,412", tone: "neutral", note: "codes, reminders, alerts" },
    { key: "bounced", label: "Bounced", value: "37", tone: "warn", note: "0.4%" },
  ]);
  await expect(fetchEmailLog("next page")).resolves.toEqual([
    { at: "2026-11-30T03:32:00Z", at_label: "30 Nov 09:02", to_masked: "r•••@example.test", email_label: "Monthly reminder", came_back: "Bounced or complaint", action_label: "" },
    { at: "2026-11-29T03:32:00Z", at_label: "29 Nov 09:02", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: "Sent", action_label: "" },
  ]);
  expect(fetch.mock.calls.map(call => call[0])).toEqual(["/admin/api/email/tiles", "/admin/api/email/log?cursor=next%20page"]);
});
// fix/admin-rc6: the backend answers {"id"} and refuses an empty end date.
it("setBanner sends no empty end date and keeps the sent values", async () => {
  const bodies: unknown[] = [];
  vi.stubGlobal("fetch", async (_path: string, init: RequestInit) => { bodies.push(JSON.parse(String(init.body))); return new Response(JSON.stringify({ id: "banner-1" }), { status: 201 }); });
  const saved = await setBanner({ text: "Synthetic notice", tone: "info", starts_at: "2026-12-14T09:00:00+05:30", ends_at: "", reason: "Planned work" });
  expect(bodies[0]).toMatchObject({ ends_at: null });
  expect(saved).toMatchObject({ id: "banner-1", text: "Synthetic notice", tone: "info" });
});

it("default_log_shows_all_rows", async () => {
  const fetch = vi.fn(async (path: string) =>
    new Response(
      JSON.stringify(
        path.includes("/log")
          ? [
              { at: "2026-11-30T03:32:00Z", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: false },
              { at: "2026-11-29T03:32:00Z", to_masked: "b•••@example.test", email_label: "Monthly reminder", came_back: true },
            ]
          : { sent: 1, delivered: 1, bounced: 1, bounced_pct: "50.0" },
      ),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  render(<MemoryRouter><EmailPage me={emailOwner} /></MemoryRouter>);
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-email-row")).toHaveLength(2));
  expect(screen.getByRole("checkbox", { name: "Sent only" })).not.toBeChecked();
  expect(fetch.mock.calls.map(c => c[0])).toContain("/admin/api/email/log");
});

it("sent_only_toggle_requests_status_sent", async () => {
  const fetch = vi.fn(async (path: string) =>
    new Response(
      JSON.stringify(
        path.includes("/log")
          ? [{ at: "2026-11-30T03:32:00Z", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: false }]
          : { sent: 1, delivered: 1, bounced: 0, bounced_pct: "0.0" },
      ),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  render(<MemoryRouter><EmailPage me={emailOwner} /></MemoryRouter>);
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-email-row")).toHaveLength(1));
  fireEvent.click(screen.getByRole("checkbox", { name: "Sent only" }));
  await waitFor(() => expect(fetch.mock.calls.map(c => c[0])).toContain("/admin/api/email/log?status=sent"));
});

it("sent_tile_equals_rows_when_toggle_on", async () => {
  const fetch = vi.fn(async (path: string) => {
    if (path.includes("/tiles")) {
      return new Response(JSON.stringify({ sent: 3, delivered: 3, bounced: 2, bounced_pct: "40.0" }));
    }
    if (path.includes("status=sent")) {
      return new Response(
        JSON.stringify([
          { at: "2026-11-30T03:32:00Z", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: false },
          { at: "2026-11-29T03:32:00Z", to_masked: "b•••@example.test", email_label: "Sign-in code", came_back: false },
          { at: "2026-11-28T03:32:00Z", to_masked: "c•••@example.test", email_label: "Sign-in code", came_back: false },
        ]),
      );
    }
    return new Response(
      JSON.stringify([
        { at: "2026-11-30T03:32:00Z", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: false },
        { at: "2026-11-29T03:32:00Z", to_masked: "b•••@example.test", email_label: "Sign-in code", came_back: false },
        { at: "2026-11-28T03:32:00Z", to_masked: "c•••@example.test", email_label: "Sign-in code", came_back: false },
        { at: "2026-11-27T03:32:00Z", to_masked: "d•••@example.test", email_label: "Monthly reminder", came_back: true },
        { at: "2026-11-26T03:32:00Z", to_masked: "e•••@example.test", email_label: "Monthly reminder", came_back: true },
      ]),
    );
  });
  vi.stubGlobal("fetch", fetch);
  render(<MemoryRouter><EmailPage me={emailOwner} /></MemoryRouter>);
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-email-row")).toHaveLength(5));
  fireEvent.click(screen.getByRole("checkbox", { name: "Sent only" }));
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-email-row")).toHaveLength(3));
  expect(screen.getAllByTestId("mf-ad-email-tile")[0]).toHaveTextContent("3");
});
