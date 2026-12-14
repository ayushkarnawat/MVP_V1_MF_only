import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { WatchlistRow } from "./WatchlistRow";
import type { WatchlistRow as Row } from "../types";
import { exploreCopy, exploreWatchlistCopy as copy } from "../exploreCopy";
import four from "../fixtures/watchlist_four.json";
import stale from "../fixtures/watchlist_stale.json";
import { formatDate } from "../exploreFormat";
import { paths } from "@/shell/nav/paths";
import { formatPercent } from "@/lib/format";

function mount(row: Row, busy = false) {
  const onAlerts = vi.fn(), onRemove = vi.fn();
  const view = renderInShell(<table><tbody><WatchlistRow row={row} onAlerts={onAlerts} onRemove={onRemove} busy={busy} /></tbody></table>);
  return { ...view, onAlerts, onRemove };
}
it("shows the held fund after its category", () => {
  mount(four.rows[0]);
  const row = screen.getByTestId("ex-watch-row");
  expect(row.tagName).toBe("TR");
  expect(within(row).getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
  expect(within(row).getByTestId("scheme-logo")).toBeVisible();
});
// `held` is required in the adopted wire type (H2-10), so the old "field absent" case became "held: false".
it("omits the badge when the fund is not held", () => {
  mount({ ...four.rows[0], held: false });
  expect(screen.queryByTestId("ex-held-badge")).toBeNull();
});
it("renders nothing for an empty change list", () => {
  mount(four.rows[3]);
  expect(screen.getByTestId("ex-watch-changed")).toBeEmptyDOMElement();
});
it("links the fund name to its Explore page", () => {
  mount(four.rows[0]);
  expect(screen.getByRole("link", { name: four.rows[0].name })).toHaveAttribute("href", paths.explore.fund(four.rows[0].scheme_id));
});
it("renders a change line exactly as supplied without inferred emphasis", () => {
  mount(four.rows[1]);
  const cell = screen.getByTestId("ex-watch-changed");
  expect(cell).toHaveTextContent(four.rows[1].what_changed[0]);
  expect(cell.querySelector("strong, b")).toBeNull();
});
it.each([true, false])("shows alerts on or off and calls the switch callback for %s", alerts => {
  const row = { ...four.rows[0], alerts };
  const { onAlerts } = mount(row);
  const toggle = screen.getByTestId("ex-watch-alerts");
  expect(toggle).toHaveRole("switch");
  expect(toggle).toHaveAttribute("aria-checked", String(alerts));
  expect(toggle).toHaveAccessibleName(copy.alertsLabel.replace("{fund}", row.name));
  expect(toggle).toHaveTextContent(alerts ? copy.on : copy.off);
  fireEvent.click(toggle);
  expect(onAlerts).toHaveBeenCalledExactlyOnceWith(row.scheme_id, !alerts);
});
it("removes by scheme id and disables writes while busy", () => {
  const { onRemove, rerender } = mount(four.rows[0]);
  expect(screen.getByTestId("ex-watch-remove")).toHaveAccessibleName(copy.removeLabel.replace("{fund}", four.rows[0].name));
  fireEvent.click(screen.getByTestId("ex-watch-remove"));
  expect(onRemove).toHaveBeenCalledExactlyOnceWith(four.rows[0].scheme_id);
  rerender(<table><tbody><WatchlistRow row={four.rows[0]} onAlerts={vi.fn()} onRemove={onRemove} busy /></tbody></table>);
  expect(screen.getByTestId("ex-watch-remove")).toBeDisabled();
  expect(screen.getByTestId("ex-watch-alerts")).toBeDisabled();
});
it("keeps a missing price row with three unavailable figures", () => {
  mount(stale.rows[1]);
  const cells = within(screen.getByTestId("ex-watch-row")).getAllByRole("cell");
  for (const cell of cells.slice(1, 4)) expect(cell).toHaveTextContent(formatPercent(null));
});
it("shows a stale NAV with its own date", () => {
  mount(stale.rows[0]);
  expect(screen.getByTestId("ex-watch-row")).toHaveTextContent(copy.asOf.replace("{date}", formatDate(stale.rows[0].nav_date)));
});
