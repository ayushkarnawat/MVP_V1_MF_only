import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatPercent } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { renderInShell } from "@/shell/testing";
import * as api from "../api";
import { exploreCopy, exploreSimilarCopy as copy } from "../exploreCopy";
import golden from "../fixtures/similar.json";
import { similarFundsSchema, type SimilarFundsResult } from "../types";
import { SimilarFunds } from "./SimilarFunds";

const ID = golden.scheme_id;

function fixture(change?: (value: SimilarFundsResult) => void): SimilarFundsResult {
  const value = structuredClone(golden) as SimilarFundsResult;
  change?.(value);
  expect(similarFundsSchema.check(value, "similar")).toEqual([]);
  return value;
}

beforeEach(() => { vi.spyOn(api, "getSimilarFunds").mockResolvedValue(fixture()); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

async function ready(value = fixture()) {
  vi.mocked(api.getSimilarFunds).mockResolvedValue(value);
  const rendered = renderInShell(<SimilarFunds schemeId={ID} />);
  await screen.findByTestId("ex-similar-table");
  return rendered;
}

it("shows the title and four unsortable columns with rows in stored order", async () => {
  await ready();
  expect(api.getSimilarFunds).toHaveBeenCalledWith(ID, expect.any(AbortSignal));
  const block = screen.getByTestId("ex-similar-block");
  expect(within(block).getAllByRole("heading", { level: 3, name: (n: string) => n === copy.title })).toEqual([screen.getByTestId("ex-similar-title")]);
  expect(within(block).getByTestId("ex-similar-sub").textContent).toBe(copy.subline);
  const table = within(block).getByRole("table", { name: (n: string) => n === copy.title });
  expect(table).toBe(screen.getByTestId("ex-similar-table"));
  const headers = within(table).getAllByRole("columnheader");
  expect(headers.map(node => node.textContent)).toEqual([copy.colFund, copy.col1y, copy.col3y, copy.colCost]);
  for (const header of headers) {
    expect(header).toHaveAttribute("scope", "col");
    expect(within(header).queryByRole("button")).toBeNull();
  }
  expect(within(block).queryAllByTestId(/^ex-table-sort-/)).toHaveLength(0);
  const rows = within(table).getAllByTestId("ex-similar-row");
  expect(rows).toHaveLength(3);
  expect(rows.map(row => within(row).getByTestId("ex-similar-row-link").textContent)).toEqual(golden.rows.map(row => row.name));
  for (const [index, row] of rows.entries()) {
    const data = golden.rows[index];
    const cells = within(row).getAllByRole("cell");
    expect(cells).toHaveLength(4);
    const link = within(row).getByRole("link", { name: (n: string) => n === data.name });
    expect(link).toBe(within(row).getByTestId("ex-similar-row-link"));
    expect(link).toHaveAttribute("href", paths.explore.fund(data.scheme_id));
    expect(cells[0]).toContainElement(link);
    expect(cells[0]).toHaveTextContent(data.amc_name);
    expect(within(cells[0]).getByTestId("scheme-logo")).toBeInTheDocument();
    expect(cells.slice(1).map(cell => cell.textContent)).toEqual([
      formatPercent(data.ret_1y, { digits: 1 }), formatPercent(data.ret_3y, { digits: 1 }),
      formatPercent(data.ter, { digits: 2 }),
    ]);
    expect(within(row).queryAllByTestId("ex-held-badge")).toHaveLength(data.held ? 1 : 0);
  }
  expect(within(block).getAllByTestId("ex-held-badge")).toHaveLength(1);
  const missing = within(rows[2]).getAllByRole("cell");
  for (const cell of [missing[1], missing[3]]) {
    expect(cell.textContent).toBe("—"); expect(cell).not.toHaveTextContent("0");
  }
  expect(within(block).getByTestId("ex-similar-note").textContent).toBe(exploreCopy.disclosureCaveat);
});

it("preserves reversed API order", async () => {
  const value = fixture(data => { data.rows.reverse(); });
  await ready(value);
  expect(screen.getAllByTestId("ex-similar-row-link").map(node => node.textContent)).toEqual(value.rows.map(row => row.name));
});

it("renders only the first five rows", async () => {
  const value = fixture(data => {
    data.rows = Array.from({ length: 6 }, (_, index) => ({ ...data.rows[0],
      scheme_id: `00000000-0000-0000-0000-${String(index + 100).padStart(12, "0")}`, name: `Example Peer ${index + 1}`,
    }));
  });
  await ready(value);
  expect(screen.getAllByTestId("ex-similar-row-link").map(node => node.textContent)).toEqual(value.rows.slice(0, 5).map(row => row.name));
});

it("shows no advice rank compare control or overlap percentage", async () => {
  await ready();
  const block = screen.getByTestId("ex-similar-block");
  expect(block).not.toHaveTextContent(/\b(best|recommended|top|compare|rank)\b/i);
  expect(within(block).queryByRole("button")).toBeNull();
  expect(within(block).queryAllByTestId(/overlap/)).toHaveLength(0);
  const withoutFigures = block.cloneNode(true) as HTMLElement;
  for (const row of withoutFigures.querySelectorAll('[data-testid="ex-similar-row"]')) {
    for (const cell of Array.from(row.querySelectorAll("td")).slice(1)) cell.remove();
  }
  expect(withoutFigures.textContent).not.toContain("%");
});

it.each(["no_similar", "metrics_not_ready"] as const)("renders nothing for %s while keeping its sibling", async reason => {
  vi.mocked(api.getSimilarFunds).mockResolvedValue(fixture(value => {
    value.rows = []; value.reason = reason;
    if (reason === "metrics_not_ready") { value.as_of = null; value.computed_at = null; }
  }));
  renderInShell(<><SimilarFunds schemeId={ID} /><p data-testid="sibling" /></>);
  await waitFor(() => expect(screen.queryByTestId("ex-similar-loading")).toBeNull());
  expect(api.getSimilarFunds).toHaveBeenCalledWith(ID, expect.any(AbortSignal));
  expect(screen.queryByTestId("ex-similar-block")).toBeNull();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("keeps loading inside the block and leaves its sibling present", () => {
  vi.mocked(api.getSimilarFunds).mockReturnValue(new Promise(() => {}));
  renderInShell(<><SimilarFunds schemeId={ID} /><p data-testid="sibling" /></>);
  const block = screen.getByTestId("ex-similar-block");
  expect(within(within(block).getByTestId("ex-similar-loading")).getByRole("status")).toBeInTheDocument();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("keeps failure inside the block and retries while preserving its sibling", async () => {
  vi.mocked(api.getSimilarFunds).mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<><SimilarFunds schemeId={ID} /><p data-testid="sibling" /></>);
  const error = await screen.findByTestId("ex-similar-error");
  expect(screen.getByTestId("ex-similar-block")).toContainElement(error);
  expect(error).toHaveAttribute("role", "alert");
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
  expect(api.getSimilarFunds).toHaveBeenCalledTimes(1);
  vi.mocked(api.getSimilarFunds).mockResolvedValue(fixture());
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findByTestId("ex-similar-table");
  expect(api.getSimilarFunds).toHaveBeenCalledTimes(2);
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});
