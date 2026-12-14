import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { shortCategory } from "@/features/individual-fund/fundFormat";
import { renderInShell } from "@/shell/testing";
import { exploreCopy as copy } from "../exploreCopy";
import notHeld from "../../individual-fund/fixtures/summary_not_held.json";
import held from "../fixtures/summary_held.json";
import type { SummaryResponse } from "../types";
import { FundHeader } from "./FundHeader";

it("shows a not-held header with the name, plan, category and fund house", () => {
  renderInShell(<FundHeader summary={notHeld as SummaryResponse} held={false} />);
  const header = screen.getByTestId("ex-fund-header");
  expect(within(header).getByRole("heading", { level: 1, name: notHeld.scheme.name })).toBeInTheDocument();
  expect(header).toHaveTextContent(notHeld.scheme.plan);
  expect(header).toHaveTextContent(notHeld.scheme.amc_name);
  expect(header).toHaveTextContent(shortCategory(notHeld.scheme.category));
  expect(header).toHaveTextContent(copy.notHeld);
  expect(screen.queryByTestId("ex-fund-held-badge")).not.toBeInTheDocument();
  expect(within(header).queryByRole("button")).not.toBeInTheDocument();
});
it("shows the held badge without changing the fund name", () => {
  renderInShell(<FundHeader summary={held as SummaryResponse} held />);
  expect(screen.getByTestId("ex-fund-held-badge")).toHaveTextContent(copy.alreadyHeld);
  expect(screen.queryByText(copy.notHeld)).not.toBeInTheDocument();
});
it("renders Note and the optional star and compare nodes only when supplied", () => {
  const onNote = vi.fn();
  renderInShell(<FundHeader summary={notHeld as SummaryResponse} held={false} onNote={onNote} star={<button>{copy.stocks}</button>} compare={<button>{copy.fundHouses}</button>} />);
  fireEvent.click(screen.getByRole("button", { name: copy.fund.note }));
  expect(onNote).toHaveBeenCalledOnce();
  expect(screen.getByRole("button", { name: copy.stocks })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: copy.fundHouses })).toBeInTheDocument();
});
