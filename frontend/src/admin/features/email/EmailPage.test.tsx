import { cleanup, render, screen } from "@testing-library/react";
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
  fetch.mockImplementation(async (path: string) => new Response(JSON.stringify(path.includes("/log") ? emailMockup.rows : emailMockup.tiles)));
  await expect(fetchEmailTiles()).resolves.toEqual(emailMockup.tiles); await expect(fetchEmailLog("next page")).resolves.toEqual(emailMockup.rows);
  expect(fetch.mock.calls.map(call => call[0])).toEqual(["/admin/api/email", "/admin/api/email/log?cursor=next%20page"]);
});
