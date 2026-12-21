import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { exploreCopy, exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import { overviewSchema, reportCardSchema, reportUnavailableSchema } from "../types";
import type { ReportCard as ReportCardData, MissingTag } from "../types";
import golden from "../fixtures/overview_report_ready.json";
import unavailable from "../fixtures/overview.json";
import { ReportCard } from "./ReportCard";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
function card(patch: (value: ReportCardData) => void = () => {}) {
  const value = checked(reportCardSchema, structuredClone(golden.report_card)); patch(value);
  checked(overviewSchema, { ...structuredClone(golden), report_card: value }); return value;
}
function mount(value = card()) { return renderInShell(<ReportCard card={value} categoryLabel="Flexi Cap" />); }
function tag(key: string) { const value = screen.getAllByTestId("ex-ov-report-tag").find(item => item.dataset.key === key); if (!value) throw new Error(key); return within(value); }

it("shows six labelled tags in payload order and the neutral disclaimer", () => {
  const value = card(); mount(value);
  expect(screen.getByRole("heading", { name: (n: string) => n === exploreCopy.fund.reportCard })).toBeInTheDocument();
  expect(screen.getByText(copy.reportSub)).toBeInTheDocument();
  expect(screen.getAllByTestId("ex-ov-report-tag").map(item => item.dataset.key)).toEqual(value.tags.map(item => item.key));
  for (const item of value.tags) expect(tag(item.key).getByText(copy.tagLabels[item.key])).toBeInTheDocument();
  expect(screen.getByTestId("ex-ov-report-disclaimer").textContent).toBe(copy.disclaimer);
});
it("describes returns against the lower-cased category", () => {
  mount(); expect(tag("returns").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.returnsLine, { pct: formatPercent("82.0", { digits: 0 }), category: "flexi cap" }));
  expect(tag("returns").getByTestId("ex-ov-report-word")).toHaveTextContent(golden.report_card.tags[0].word!);
});
it("describes benchmark wins and total rolling periods", () => {
  mount(); expect(tag("consistency").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.consistencyLine, { wins: 31, total: 37 }));
  expect(tag("consistency").getByTestId("ex-ov-report-word")).toHaveTextContent(golden.report_card.tags[1].word!);
});
it("describes the published riskometer level", () => {
  mount(); expect(tag("risk").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.riskometerLine, { word: "Very High" }));
  expect(tag("risk").getByTestId("ex-ov-report-word").textContent).toBe("Very High");
});
it("describes risk from volatility when it is a level tag", () => {
  mount(card(value => { value.tags[2] = { key: "risk", status: "ready", band: "above", word: "Above avg", pct: "70.0", peers: 44, small_peer_group: false, basis: "volatility_3y" }; }));
  expect(tag("risk").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.riskLevelLine, { pct: formatPercent("70.0", { digits: 0 }) }));
});
it("describes cost with the complement of the level percentile", () => {
  mount();
  // The backend sends level pct 39.0; cheaper than is 100 - pct = 61.0.
  expect(tag("cost").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.costLine, { pct: formatPercent("61.0", { digits: 0 }) }));
});
it("rounds the cost complement once from the exact value", () => {
  mount(card(value => {
    const cost = value.tags.find(item => item.key === "cost");
    if (!cost || cost.status !== "ready" || cost.key !== "cost") throw new Error("cost");
    cost.pct = "38.55";
  }));
  expect(tag("cost").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.costLine, { pct: formatPercent("61.45", { digits: 0 }) }));
});
it("describes size with its percentile and payload word", () => {
  mount(); expect(tag("fund_size").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.sizeLine, { pct: formatPercent("70.0", { digits: 0 }) }));
  expect(tag("fund_size").getByTestId("ex-ov-report-word").textContent).toBe("Large");
});
it("keeps the manager tenure decimal", () => {
  mount(); expect(tag("manager").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.managerLine, { years: "7.6" }));
  expect(tag("manager").getByTestId("ex-ov-report-word").textContent).toBe(fill(copy.managerValue, { years: "7.6" }));
});
it("shows a too-new reason without a word or percentage", () => {
  mount(card(value => { value.tags[0] = { key: "returns", status: "unavailable", reason: "history_under_3_years" }; }));
  expect(tag("returns").getByTestId("ex-ov-report-line").textContent).toBe(copy.missing.history_under_3_years);
  expect(tag("returns").queryByTestId("ex-ov-report-word")).not.toBeInTheDocument();
  expect(tag("returns").getByTestId("ex-ov-report-line")).not.toHaveTextContent("%");
});
it("explains every missing tag reason", () => {
  for (const reason of Object.keys(copy.missing) as MissingTag["reason"][]) {
    const view = mount(card(value => { value.tags[0] = { key: "returns", status: "unavailable", reason }; }));
    expect(tag("returns").getByTestId("ex-ov-report-line").textContent).toBe(copy.missing[reason]); view.unmount();
  }
});
it("flags a small peer group only when the payload says so", () => {
  const normal = mount(); expect(screen.queryByTestId("ex-ov-report-small-group")).not.toBeInTheDocument(); normal.unmount();
  mount(card(value => { value.pool.flag = "small_peer_group"; value.pool.size = 7; }));
  expect(screen.getByTestId("ex-ov-report-small-group").textContent).toBe(fill(copy.smallPeerGroup, { peers: 7 }));
});
it("opens the explanation of how tags are set", () => {
  mount(); const button = screen.getByRole("button", { name: (n: string) => n === copy.howTagsSet });
  expect(button).toBe(screen.getByTestId("ex-ov-report-how")); expect(button).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByTestId("ex-ov-report-how-body")).not.toBeInTheDocument(); fireEvent.click(button);
  expect(button).toHaveAttribute("aria-expanded", "true");
  expect(screen.getByTestId("ex-ov-report-how-body").textContent).toBe(fill(copy.howTagsBody, { peers: 44 }));
});
it("renders nothing before the report is computed", () => {
  const value = checked(overviewSchema, unavailable);
  const { container } = renderInShell(<ReportCard card={value.report_card} categoryLabel="Flexi Cap" />); expect(container).toBeEmptyDOMElement();
});
it("explains an undersized pool without showing tags", () => {
  renderInShell(<ReportCard card={checked(reportUnavailableSchema, { status: "unavailable", reason: "pool_under_minimum" })} categoryLabel="Flexi Cap" />);
  expect(screen.getByRole("heading", { name: (n: string) => n === exploreCopy.fund.reportCard })).toBeInTheDocument();
  expect(screen.getByTestId("ex-ov-report-unavailable").textContent).toBe(copy.poolUnderMinimum);
  expect(screen.queryByTestId("ex-ov-report-tag")).not.toBeInTheDocument();
});

it("report_card_shows_ratio_when_no_percentile", () => {
  mount(
    card((value) => {
      value.tags[3] = {
        key: "cost",
        status: "unavailable",
        reason: "no_cost_data",
        expense_ratio_value: "0.38",
        expense_ratio_as_of: "2026-10",
      };
    })
  );
  expect(tag("cost").getByTestId("ex-ov-report-line")).toHaveTextContent("Expense ratio 0.38%.");
});

it("report_card_keeps_comparison_sentence_when_percentile_exists", () => {
  mount();
  expect(tag("cost").getByTestId("ex-ov-report-line")).toHaveTextContent(
    fill(copy.costLine, { pct: formatPercent("61.0", { digits: 0 }) })
  );
});

it("percentile_line_hidden_when_rank_switch_off", () => {
  mount(card(value => { value.pool.flag = "not_ranked"; }));
  expect(screen.getByTestId("ex-ov-report")).toBeInTheDocument();
  expect(screen.queryByText(/Better than/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/Cheaper than/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/Larger than/i)).not.toBeInTheDocument();
  expect(tag("manager").getByTestId("ex-ov-report-line").textContent).toBe(fill(copy.managerLine, { years: "7.6" }));
});

it("no_doubled_fund_word", () => {
  renderInShell(<ReportCard card={card()} categoryLabel="Small Cap Fund" />);
  const line = tag("returns").getByTestId("ex-ov-report-line").textContent ?? "";
  expect(line).not.toMatch(/\bfund\s+funds\b/i);
  expect(line).toBe(fill(copy.returnsLineCategoryAsShown, { pct: formatPercent("82.0", { digits: 0 }), category: "small cap fund" }));
});

it("percentile_hidden_when_rank_visible_false", () => {
  mount(card(value => { value.rank_visible = false; }));
  expect(screen.getByTestId("ex-ov-report")).toBeInTheDocument();
  expect(screen.queryByText(/Better than/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/Cheaper than/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/Larger than/i)).not.toBeInTheDocument();
});
it("uses neutral descriptions in the visible card", () => {
  mount(); expect(screen.getByTestId("ex-ov-report").textContent).not.toMatch(/\b(best|worst|buy|sell|avoid|recommend\w*|good|bad)\b/i);
});
it("shows no score or rank and never relies on tone alone", () => {
  const { container } = mount(); expect(screen.getByTestId("ex-ov-report").textContent).not.toMatch(/\b(rank|score)\b/i);
  expect(container.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const item of container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
