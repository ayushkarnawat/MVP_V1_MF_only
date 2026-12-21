import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { exploreCopy } from "../exploreCopy";
import search from "../fixtures/search.json";
import type { FundRow } from "../types";
import { FundResultRow } from "./FundResultRow";

const row: FundRow = { ...search.all_funds[0], plan: "direct", option: "growth" };

it("renders a fund as an option with its name and supplied metadata", () => {
  render(<FundResultRow row={row} selected={false} />);
  const option = screen.getByRole("option");
  expect(screen.getByTestId("ex-search-row")).toBe(option);
  expect(option).toHaveTextContent(row.name);
  expect(option).toHaveTextContent(row.amc_name);
  expect(option).toHaveTextContent(row.category);
  expect(option).toHaveAttribute("aria-selected", "false");
});

it("announces the selected fund row", () => {
  render(<FundResultRow row={row} selected />);
  expect(screen.getByRole("option")).toHaveAttribute("aria-selected", "true");
});

it("shows a held badge only while the payload says the fund is held", () => {
  const { rerender } = render(<FundResultRow row={{ ...row, held: true }} selected={false} />);
  expect(screen.getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
  rerender(<FundResultRow row={row} selected={false} />);
  expect(screen.queryByTestId("ex-held-badge")).not.toBeInTheDocument();
});

it("shows only the approved held badge text and never composes member wording on the client", () => {
  // Owner decision 7 Dec: the search contract carries `held: boolean` only; a member-specific "held by"
  // line needs a backend field (not in release 1), so the client must not invent one.
  render(<FundResultRow row={{ ...row, held: true }} selected={false} />);
  expect(screen.getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
  expect(screen.getByRole("option")).not.toHaveTextContent(/held by/i);
});
