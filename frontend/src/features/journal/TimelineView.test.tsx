import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { TimelineView } from "./TimelineView";
import { TIMELINE_EVENTS } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
afterEach(cleanup);
it("marks imported history only on the historical timeline row", () => {
  render(<TimelineView events={TIMELINE_EVENTS} />);
  const rows = screen.getAllByTestId("mf-02-timeline-row"); expect(rows).toHaveLength(2);
  const history = rows.find(row => row.textContent?.includes(TIMELINE_EVENTS[0].text));
  const later = rows.find(row => row.textContent?.includes(TIMELINE_EVENTS[1].text));
  expect(history).toHaveTextContent(copy.NEW_fromHistory); expect(later).not.toHaveTextContent(copy.NEW_fromHistory);
});
