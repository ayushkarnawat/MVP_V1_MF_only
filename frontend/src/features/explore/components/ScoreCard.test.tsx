import { act, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreCopy, exploreScoreCardCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import golden from "../fixtures/score.json";
import { scoreSchema } from "../types";
import type { FundScore, NotScoredReason } from "../types";
import { ScoreCard } from "./ScoreCard";

function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function fixture(patch: (value: FundScore) => void = () => {}) {
  const value = structuredClone(golden) as FundScore;
  patch(value);
  return checked(scoreSchema, value) as FundScore;
}
const ID = golden.scheme_id;
// Backend score_card.NOT_SCORED_TEXT_KEYS, pinned here by reason and text_key.
const notScoredTextKeys = {
  plan_unknown: "not_scored.plan_unknown",
  out_of_scope: "not_scored.out_of_scope",
  small_group: "not_scored.small_group",
  history_under_3_years: "not_scored.history_under_3_years",
  no_published_score: "not_scored.no_published_score",
} as const;
function notScored(reason: NotScoredReason) {
  return fixture(value => {
    value.state = "not_scored"; value.reason = reason; value.text_key = notScoredTextKeys[reason];
    value.score = null; value.band = null; value.rank = null; value.score_as_of = null;
    value.methodology_version = null; value.category = null; value.plan = null;
    value.peer_count = null; value.peer_scores = []; value.previous = null; value.change = null;
    value.display_only = {}; value.bars = value.bars.map(bar => ({ ...bar, score: null, raw: null }));
  });
}
beforeEach(() => { vi.spyOn(api, "getFundScore").mockResolvedValue(fixture()); });
afterEach(() => vi.restoreAllMocks());
async function ready(value = fixture()) {
  vi.mocked(api.getFundScore).mockResolvedValue(value);
  const view = renderInShell(<ScoreCard schemeId={ID} />);
  await screen.findByTestId("ex-score-state");
  return view;
}

it("renders nothing while pending, on failure or when the score is off and preserves its sibling", async () => {
  for (const mode of ["pending", "error", "off"] as const) {
    const spy = vi.mocked(api.getFundScore);
    if (mode === "pending") spy.mockReturnValue(new Promise(() => {}));
    else if (mode === "error") spy.mockRejectedValue(new ApiError(500, "x"));
    else spy.mockResolvedValue(checked(scoreSchema, { status: "unavailable", reason: "score_off" }));
    let view!: ReturnType<typeof renderInShell>;
    await act(async () => {
      view = renderInShell(<><div data-testid="score-slot"><ScoreCard schemeId={ID} /></div><p data-testid="sibling" /></>);
    });
    expect(screen.getByTestId("score-slot")).toBeEmptyDOMElement();
    expect(screen.queryByTestId("ex-score-card")).toBeNull();
    expect(screen.getByTestId("sibling")).toBeInTheDocument();
    view.unmount();
  }
});

it("requests the score and shows the ready decimal, stored band and score date with method version", async () => {
  await ready();
  expect(vi.mocked(api.getFundScore).mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
  expect(screen.getByTestId("ex-score-state")).toHaveAttribute("data-state", "ready");
  expect(screen.getByTestId("ex-score-value").textContent).toBe(golden.score);
  expect(screen.getByTestId("ex-score-band").textContent).toBe(golden.band);
  expect(screen.getByTestId("ex-score-asof").textContent).toBe(fill(copy.asOf, { date: formatDate("2026-11-30"), version: "2.0" }));
});

it.each(["direct", "regular"] as const)("shows the rank with the %s plan and score date when the backend allows it", async plan => {
  await ready(fixture(value => { value.plan = plan; }));
  expect(screen.getByTestId("ex-score-rank").textContent).toBe(fill(copy.rank, {
    rank: 2, peers: 25, category: "Large Cap",
    plan: plan === "direct" ? exploreCopy.category.planDirect : exploreCopy.category.planRegular,
    date: formatDate("2026-11-30"),
  }));
});

it("omits the rank and every rank word when the backend hides rank", async () => {
  await ready(fixture(value => { value.rank_visible = false; value.rank = null; }));
  expect(screen.queryByTestId("ex-score-rank")).toBeNull();
  expect(screen.getByTestId("ex-score-card")).not.toHaveTextContent(/\brank\b/i);
});

it.each(["plan", "score_as_of"] as const)("omits the rank when %s is missing", async key => {
  await ready(fixture(value => { value[key] = null; }));
  expect(screen.queryByTestId("ex-score-rank")).toBeNull();
});

it("omits a null rank for a provisional tier even with the rank flag on", async () => {
  await ready(fixture(value => { value.state = "provisional"; value.flags = ["provisional"]; value.rank = null; }));
  expect(screen.queryByTestId("ex-score-rank")).toBeNull();
});

it("keeps all seven bars in API order with their labels, sent decimal values and weights", async () => {
  await ready();
  const rows = screen.getAllByTestId("ex-score-bar");
  expect(rows).toHaveLength(7);
  for (const [index, bar] of fixture().bars.entries()) {
    expect(rows[index]).toHaveAttribute("data-key", bar.key);
    expect(within(rows[index]).getByText(copy.barLabels[bar.key])).toBeInTheDocument();
    expect(within(rows[index]).getByTestId("ex-score-bar-value").textContent).toBe(bar.score);
    expect(within(rows[index]).getByTestId("ex-score-bar-weight").textContent).toBe(fill(copy.weight, { weight: bar.weight }));
  }
});

it("shows a neutral bar as a dash with its reason and no meter", async () => {
  const value = fixture(data => { data.bars[0].neutral = true; data.bars[0].score = null; data.bars[0].raw = null; });
  await ready(value);
  const row = screen.getAllByTestId("ex-score-bar")[0];
  expect(row).toHaveAttribute("data-neutral", "true");
  expect(within(row).getByTestId("ex-score-bar-value").textContent).toBe("—");
  expect(within(row).getByText(copy.barNeutral)).toBeInTheDocument();
  expect(within(row).queryByRole("meter")).toBeNull();
});

it("explains a provisional score", async () => {
  await ready(fixture(value => { value.state = "provisional"; value.rank = null; value.flags = ["provisional"]; }));
  expect(screen.getByTestId("ex-score-state")).toHaveAttribute("data-state", "provisional");
  expect(screen.getByTestId("ex-score-note").textContent).toBe(copy.notes.provisional);
});

it("names the missing metrics for an incomplete score", async () => {
  await ready(fixture(value => {
    value.state = "data_incomplete"; value.incomplete_metrics = ["sortino", "valuation"];
    value.flags = ["data_incomplete:sortino", "data_incomplete:relpe"];
    value.bars = value.bars.map(bar => bar.key === "sortino" || bar.key === "valuation" ? { ...bar, neutral: true, raw: null } : bar);
  }));
  expect(screen.getByTestId("ex-score-state")).toHaveAttribute("data-state", "data_incomplete");
  expect(screen.getByTestId("ex-score-note").textContent).toBe(fill(copy.notes.data_incomplete, { metrics: [copy.barLabels.sortino, copy.barLabels.valuation].join(", ") }));
});

it("explains a small peer group using the supplied count", async () => {
  await ready(fixture(value => { value.state = "small_peer_group"; value.peer_count = 8; value.flags = ["small_peer_group"]; value.peer_scores = value.peer_scores.slice(-8); }));
  expect(screen.getByTestId("ex-score-state")).toHaveAttribute("data-state", "small_peer_group");
  expect(screen.getByTestId("ex-score-note").textContent).toBe(fill(copy.notes.small_peer_group, { n: 8 }));
});

it.each(["2026-12-31", null])("explains a held score without a date and keeps the sent score (held_since: %s)", async heldSince => {
  await ready(fixture(value => { value.state = "held"; value.held_since = heldSince; }));
  expect(screen.getByTestId("ex-score-state")).toHaveAttribute("data-state", "held");
  expect(screen.getByTestId("ex-score-note").textContent).toBe(copy.notes.held);
  expect(screen.getByTestId("ex-score-value").textContent).toBe(golden.score);
});

it("explains every not-scored reason and matching text key without a score, band or rank", async () => {
  for (const reason of Object.keys(notScoredTextKeys) as NotScoredReason[]) {
    const value = notScored(reason);
    expect(value.text_key).toBe(`not_scored.${value.reason}`);
    const view = await ready(value);
    expect(screen.getByTestId("ex-score-state")).toHaveAttribute("data-state", "not_scored");
    expect(screen.getByTestId("ex-score-note").textContent).toBe(copy.notScored[reason]);
    for (const id of ["ex-score-value", "ex-score-band", "ex-score-rank"]) expect(screen.queryByTestId(id)).toBeNull();
    const values = screen.getAllByTestId("ex-score-bar-value");
    expect(values).toHaveLength(7);
    for (const bar of values) expect(bar.textContent).toBe("—");
    view.unmount();
  }
});

it("explains an IDCW Growth twin only when the backend marks it", async () => {
  const view = await ready();
  expect(screen.queryByTestId("ex-score-twin")).toBeNull();
  view.unmount();
  await ready(fixture(value => { value.idcw_growth_twin = true; value.basis_scheme_id = "00000000-0000-0000-0000-000000000003"; }));
  expect(screen.getByTestId("ex-score-twin").textContent).toBe(copy.growthTwin);
});

it("shows up, down, unchanged and absent change lines from the payload", async () => {
  for (const change of ["1.2", "-0.8", "0.0", null]) {
    const view = await ready(fixture(value => { value.change = change; }));
    if (change === null) expect(screen.queryByTestId("ex-score-change")).toBeNull();
    else {
      const template = change === "1.2" ? copy.changeUp : change === "-0.8" ? copy.changeDown : copy.changeSame;
      expect(screen.getByTestId("ex-score-change").textContent).toBe(fill(template, { change: formatPoints(change, { digits: 1 }).replace(/^-/, "−"), date: formatDate("2026-10-31") }));
      for (const node of screen.getByTestId("ex-score-card").querySelectorAll("[data-tone]")) expect(node.textContent).toMatch(/[+\-▲▼=≠]/);
    }
    view.unmount();
  }
});

it("never mentions v1 or gives advice", async () => {
  await ready();
  expect(screen.getByTestId("ex-score-card")).not.toHaveTextContent(/\bv1\b/i);
  expect(screen.getByTestId("ex-score-card")).not.toHaveTextContent(/\b(buy|sell|recommend\w*|best|invest now)\b/i);
});

it("frames the score as a named section with the category subline and date inside", async () => {
  await ready();
  const card = screen.getByTestId("ex-score-card");
  expect(card.tagName).toBe("SECTION");
  expect(screen.getByRole("region", { name: (n: string) => n === copy.cardTitle })).toBe(card);
  expect(within(card).getByRole("heading", { name: (n: string) => n === copy.cardTitle })).toBeInTheDocument();
  expect(within(card).getByText(fill(copy.cardSub, { category: "Large Cap" }))).toBeInTheDocument();
  expect(card).toContainElement(screen.getByTestId("ex-score-asof"));
});

it("groups the one-decimal score and band word in the headline without a whole-digit ScoreChip", async () => {
  await ready();
  const headline = screen.getByTestId("ex-score-headline");
  expect(headline).toContainElement(screen.getByTestId("ex-score-value"));
  expect(headline).toContainElement(screen.getByTestId("ex-score-band"));
  expect(screen.getByTestId("ex-score-value").textContent).toBe(golden.score);
  expect(screen.getByTestId("ex-score-band").textContent).toBe(golden.band);
  expect(screen.queryByTestId("ex-score-chip")).toBeNull();
});

it("orders each bar label, weight, accessible meter and value as a row", async () => {
  await ready();
  for (const [index, bar] of fixture().bars.entries()) {
    const row = within(screen.getAllByTestId("ex-score-bar")[index]);
    const label = row.getByText(copy.barLabels[bar.key]);
    const weight = row.getByTestId("ex-score-bar-weight");
    const meter = row.getByRole("meter", { name: (n: string) => n === copy.barLabels[bar.key] });
    const value = row.getByTestId("ex-score-bar-value");
    expect(meter).toHaveAttribute("aria-valuemin", "0");
    expect(meter).toHaveAttribute("aria-valuemax", "100");
    expect(meter).toHaveAttribute("aria-valuenow", String(Number(bar.score)));
    for (const [first, second] of [[label, weight], [weight, meter], [meter, value]]) {
      expect(first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  }
});

it("draws ordered peer marks with a plain caption and marks the last matching score as this fund", async () => {
  for (const data of [fixture(), fixture(value => { value.peer_scores[24] = value.score!; }), fixture(value => { value.peer_scores.reverse(); })]) {
    const view = await ready(data);
    const figure = screen.getByTestId("ex-score-peers");
    expect(figure.tagName).toBe("FIGURE");
    expect(within(figure).getByRole("img", { name: (n: string) => n === fill(copy.peersChartName, { peers: 25, category: "Large Cap" }) })).toBeInTheDocument();
    const marks = within(figure).getAllByTestId("ex-score-peer");
    expect(marks).toHaveLength(25);
    // Moving the self entry in the payload must move its mark, without sorting the API's order.
    const self = marks.filter(mark => mark.getAttribute("data-self") === "true");
    expect(self).toHaveLength(1);
    expect(self[0]).toBe(marks[data.peer_scores.lastIndexOf(data.score!)]);
    expect(figure.querySelector("figcaption")?.textContent).toBe(copy.peersCaption);
    view.unmount();
  }
});

it("omits the distribution without a visible rank and for every not-scored reason", async () => {
  const values = [fixture(value => { value.rank_visible = false; value.rank = null; }),
    fixture(value => { value.rank = null; value.state = "provisional"; value.flags = ["provisional"]; }),
    ...Object.keys(notScoredTextKeys).map(reason => notScored(reason as NotScoredReason))];
  for (const value of values) {
    const view = await ready(value);
    expect(screen.queryByTestId("ex-score-peers")).toBeNull();
    view.unmount();
  }
});

it("links to the methodology route with the approved words", async () => {
  await ready();
  const link = screen.getByRole("link", { name: (n: string) => n === copy.methodLink });
  expect(link).toBe(screen.getByTestId("ex-score-method-link"));
  expect(link.textContent).toBe(copy.methodLink);
  expect(link).toHaveAttribute("href", "/explore/methodology");
});

it("refetches for a new scheme id", async () => {
  const view = await ready();
  const next = "00000000-0000-0000-0000-000000000003";
  vi.mocked(api.getFundScore).mockResolvedValue(fixture(value => { value.scheme_id = next; value.basis_scheme_id = next; }));
  view.rerender(<ScoreCard schemeId={next} />);
  await waitFor(() => expect(api.getFundScore).toHaveBeenLastCalledWith(next, expect.any(AbortSignal)));
});

it("shows the sign with the arrow", async () => {
  await ready(fixture(value => { value.change = "-0.8"; }));
  const line = screen.getByTestId("ex-score-change");
  expect(line).toHaveTextContent("▼ −0.8");
  expect(line.textContent).not.toContain("+");
});
it.each(["0.04", "-0.04"])("shows no arrow when the change rounds to zero: %s", async change => {
  await ready(fixture(value => { value.change = change; }));
  const line = screen.getByTestId("ex-score-change");
  expect(line.textContent).toBe(fill(copy.changeSame, { date: formatDate("2026-10-31") }));
  expect(line).toHaveAttribute("data-tone", "same");
  expect(line.textContent).not.toMatch(/[▲▼]/);
});
