import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { paths } from "@/shell/nav/paths";
import { formatPercent } from "@/lib/format";
import { exploreCopy as copy } from "../exploreCopy";
import fixture from "../fixtures/category_funds_flexi.json";
import ranked from "../fixtures/category_funds_flexi_ranked.json";
import type { ListFundRow } from "../types";
import type { RankedFundTableProps } from "./RankedFundTable.props";
import { RankCell } from "./RankCell";
import { ScoreChip } from "./ScoreChip";
import { RankedFundTable } from "./RankedFundTable";
afterEach(cleanup);
function mount(extra: Partial<RankedFundTableProps> = {}) {
  const props: RankedFundTableProps = { rows: fixture.rows as ListFundRow[], total: fixture.total,
    sort: { key: "ret_3y", dir: "desc" }, onSort: vi.fn(), rankVisible: false, scoreVisible: false, idPrefix: "ex-cat", ...extra };
  render(<MemoryRouter><RankedFundTable {...props} /></MemoryRouter>); return props;
}
it("keeps every rank and score element absent for the default list fixture", () => {
  mount();
  for (const id of ["ex-cat-col-rank", "ex-cat-col-score", "ex-score-rank", "ex-score-chip"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
  expect(screen.getAllByTestId("ex-cat-row")).toHaveLength(6);
});
it("shows the shared rank and score cells only for the ranked fixture", () => {
  expect(RankCell).toBeTypeOf("function"); expect(ScoreChip).toBeTypeOf("function");
  mount({ rows: ranked.rows as ListFundRow[], rankVisible: true, scoreVisible: true });
  expect(screen.getByTestId("ex-cat-col-rank")).toHaveTextContent(copy.category.colRank.replace("{total}", "6"));
  expect(screen.getByTestId("ex-cat-col-score")).toHaveTextContent(copy.category.colScore);
  expect(screen.getAllByTestId("ex-score-rank")).toHaveLength(6);
  expect(screen.getAllByTestId("ex-score-chip")).toHaveLength(6);
  expect(screen.getAllByLabelText(copy.score.notRanked)).toHaveLength(2);
  expect(screen.getAllByRole("img", { name: copy.score.notScored })).toHaveLength(2);
});
it("puts the held badge on every held row and no other row", () => {
  mount({ rows: fixture.rows.map((row, index) => ({ ...row, held: index < 2 })) as ListFundRow[] });
  screen.getAllByTestId("ex-cat-row").forEach((row, index) => {
    expect(within(row).queryAllByTestId("ex-held-badge")).toHaveLength(index < 2 ? 1 : 0);
    if (index < 2) expect(row).toHaveTextContent(copy.heldBadge);
  });
});
it("shows a limited data chip and tip for flags and dashes for missing figures", () => {
  mount(); const row = screen.getAllByTestId("ex-cat-row")[4];
  expect(within(row).getByTestId("ex-cat-chip-limited")).toHaveTextContent(copy.states.limitedData);
  expect(within(row).queryByTestId("ex-cat-chip-young")).not.toBeInTheDocument();
  const tip = within(row).getByTestId("ex-state-limited"); fireEvent.focus(tip);
  expect(screen.getByRole("tooltip")).toHaveTextContent(copy.states.expenseMissing);
  expect(within(row).getAllByRole("cell").slice(1, 5).map(cell => cell.textContent)).toEqual([formatPercent(fixture.rows[4].ret_1y), "—", "—", "—"]);
});
it("shows the young chip only with no flags and a one year return", () => {
  mount({ rows: [...fixture.rows, { ...fixture.rows[5], scheme_id: "00000000-0000-0000-0000-000000000099", ret_1y: null }] as ListFundRow[] });
  const rows = screen.getAllByTestId("ex-cat-row");
  expect(within(rows[5]).getByTestId("ex-cat-chip-young")).toHaveTextContent(copy.states.underThreeYears);
  expect(within(rows[5]).queryByTestId("ex-cat-chip-limited")).not.toBeInTheDocument();
  expect(within(rows[6]).queryByTestId("ex-cat-chip-young")).not.toBeInTheDocument();
});
it("uses a dash rather than zero for each null figure", () => {
  mount({ rows: [{ ...fixture.rows[0], ret_1y: null, ret_3y: null, ret_5y: null, ter: null, aum: null }] as ListFundRow[] });
  const cells = within(screen.getByTestId("ex-cat-row")).getAllByRole("cell").slice(1);
  expect(cells).toHaveLength(5); for (const cell of cells) expect(cell.textContent).toBe("—");
});
it("keeps server order and formats percent points and crore size", () => {
  mount({ rows: [...fixture.rows].reverse() as ListFundRow[] });
  const rows = screen.getAllByTestId("ex-cat-row");
  expect(rows.map(row => within(row).getByRole("link").textContent)).toEqual([...fixture.rows].reverse().map(row => row.name));
  const row = rows[5];
  expect(within(row).getByRole("link", { name: fixture.rows[0].name })).toHaveAttribute("href", paths.explore.fund(fixture.rows[0].scheme_id));
  expect(within(row).getByTestId("scheme-logo")).toBeInTheDocument();
  expect(row).toHaveTextContent(fixture.rows[0].amc_name);
  for (const key of ["ret_1y", "ret_3y", "ret_5y"] as const) expect(row).toHaveTextContent(formatPercent(fixture.rows[0][key]));
  expect(row).toHaveTextContent(formatPercent(fixture.rows[0].ter, { digits: 2 }));
  // aum is rupees lakh (AMFI AAUM as stored): L Cr = value / 1e7, Cr = value / 100.
  expect(row).toHaveTextContent("98,120");
});
it("uses column buttons and announces the active sort without sorting locally", () => {
  const props = mount();
  const header = screen.getByRole("columnheader", { name: copy.category.col3y });
  expect(header).toHaveAttribute("scope", "col"); expect(header).toHaveAttribute("aria-sort", "descending");
  fireEvent.click(within(header).getByRole("button")); expect(props.onSort).toHaveBeenCalledWith("ret_3y");
});
it("suppresses category rank on a fund house table even when the payload is ranked", () => {
  mount({ rows: ranked.rows as ListFundRow[], idPrefix: "ex-amc", showRank: false, rankVisible: false, scoreVisible: true,
    secondLine: "category", categoryNames: { flexi_cap: "Flexi Cap" } });
  expect(screen.queryByTestId("ex-amc-col-rank")).not.toBeInTheDocument();
  expect(screen.queryByTestId("ex-score-rank")).not.toBeInTheDocument();
  expect(screen.getByTestId("ex-amc-col-score")).toBeInTheDocument();
  for (const row of screen.getAllByTestId("ex-amc-row")) expect(row).toHaveTextContent("Flexi Cap");
});
it("does not add content for holdings attributed to another member", () => {
  mount({ rows: [{ ...fixture.rows[1], held_by_other_members: ["Synthetic Member"] }] as ListFundRow[] });
  expect(screen.queryByText("Synthetic Member")).not.toBeInTheDocument();
  expect(screen.queryByTestId("ex-held-badge")).not.toBeInTheDocument();
});
