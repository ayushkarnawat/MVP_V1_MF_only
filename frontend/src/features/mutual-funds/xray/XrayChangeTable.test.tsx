import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { XrayChangeTable } from "./XrayChangeTable";

import { openNote } from "@/lib/journal/noteIntent";
vi.mock("@/lib/journal/noteIntent", async importOriginal => ({ ...await importOriginal<typeof import("@/lib/journal/noteIntent")>(), openNote: vi.fn() }));

it("Journal wiring: X-Ray change row links its fund and stock", () => {
  render(<XrayChangeTable rows={[{ key: "stock-a", isin: "INE000A01001", name: "Alpha Industries", sector: "Industrials", previous: null, current: "2.50", delta: "2.50", kind: "new", highlighted: true, was_name: null, demerger_from: null, demerger_to: [], effective: null }]} thresholds={{ change_pct: "1", highlight_pct: "2", highlight_sector_pct: "3", exposure_pct: "5" }} previousMonth="2026-09" currentMonth="2026-10" unchangedCount={0} totalHoldings={1} schemeId="scheme-alpha" />);
  fireEvent.click(within(screen.getByTestId("mf-xr-change-row")).getByTestId("mf-02-note-this"));
  expect(openNote).toHaveBeenLastCalledWith(expect.objectContaining({ source: "xray", links: expect.arrayContaining([{ kind: "scheme", targetId: "scheme-alpha", label: expect.any(String) }, { kind: "stock", targetId: "INE000A01001", label: "Alpha Industries" }]) }));
});
