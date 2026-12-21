import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import { ImportJournalLine } from "./ImportJournalLine";
import { IMPORT_FIRST, IMPORT_LATER } from "./fixtures";
afterEach(cleanup);
it("state 5 shows one quiet line and a direct Open Journal link", () => {
  render(<MemoryRouter><ImportJournalLine summary={IMPORT_LATER} /></MemoryRouter>);
  const line = screen.getByTestId("mf-02-import-line");
  expect(line).toHaveTextContent("3 things worth noting from this statement: a new fund, a stopped SIP, a fund fully sold");
  expect(screen.getByRole("link", { name: "Open Journal" })).toHaveAttribute("href", "/portfolio/mutual-funds/journal");
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.queryByText("Write a note", { exact: true })).not.toBeInTheDocument();
});
it.each([IMPORT_FIRST, { ...IMPORT_LATER, count: 0, kinds: [] }, { ...IMPORT_LATER, first_import: true }])("hides the line for a first import or no real events", summary => {
  render(<MemoryRouter><ImportJournalLine summary={summary} /></MemoryRouter>);
  expect(screen.queryByTestId("mf-02-import-line")).not.toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "Open Journal" })).not.toBeInTheDocument();
});
