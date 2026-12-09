import { cleanup, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { fixture } from "../fixtures";
import type { WorthResponse } from "../types";
import { WorthALook } from "./WorthALook";

afterEach(cleanup);
function show(name: string) {
  const data = fixture<WorthResponse>(name);
  renderInShell(<WorthALook status="data" data={data} />);
  return data.cards[0];
}
it("weak_card_shows_headline_reason_and_open_fund_link", () => {
  const data = show("worth_weak_v2");
  const card = screen.getByTestId("worth-card-weak_fund");
  expect(within(card).getByRole("heading", { name: `${data.scheme_name} scores Weak` })).toBeInTheDocument();
  expect(within(card).getByTestId("worth-card-reason")).toHaveTextContent(String(data.evidence.reason_line));
  const link = within(card).getByTestId("worth-card-open-fund");
  expect(link).toHaveAccessibleName("Open fund");
  expect(link).toHaveAttribute("href", `/portfolio/mutual-funds/funds/${data.scheme_id}`);
});
it("band_drop_card_shows_previous_and_current_band_and_drop_line", () => {
  const data = show("worth_band_drop");
  const card = screen.getByTestId("worth-card-band_drop");
  expect(within(card).getByRole("heading", { name: `${data.scheme_name} moved down a band` })).toBeInTheDocument();
  expect(within(card).getByTestId("worth-card-band-from")).toHaveTextContent(/^Good$/);
  expect(within(card).getByTestId("worth-card-band-to")).toHaveTextContent(/^Average$/);
  expect(within(card).getByTestId("worth-card-drop-line")).toHaveTextContent(String(data.evidence.drop_line));
  expect(within(card).getByText("Band change")).toBeInTheDocument();
  expect(within(card).getByTestId("worth-card-open-fund")).toHaveAttribute("href", `/portfolio/mutual-funds/funds/${data.scheme_id}`);
});
it("chip_shows_score_band_word", () => {
  show("worth_weak_v2");
  const card = screen.getByTestId("worth-card-weak_fund");
  expect(within(card).getByText("Score: Weak")).toBeInTheDocument();
  expect(within(card).getByTestId("ex-score-chip")).toBeInTheDocument();
});
it("no_card_when_hidden_or_none", () => {
  for (const name of ["worth_unavailable", "worth_none"]) {
    const view = renderInShell(<WorthALook status="data" data={fixture<WorthResponse>(name)} />);
    expect(view.container.querySelector('[data-testid^="worth-card-"]')).toBeNull();
    view.unmount();
  }
});
it("band_drop_and_weak_cards_keep_existing_order_and_cap", () => {
  const data = fixture<WorthResponse>("worth_three_cards");
  const weak = fixture<WorthResponse>("worth_weak_v2").cards[0];
  const drop = fixture<WorthResponse>("worth_band_drop").cards[0];
  data.cards = [{ ...drop, rank: 1 }, { ...weak, rank: 2 }, data.cards[2]];
  renderInShell(<WorthALook status="data" data={data} />);
  const cards = screen.getAllByTestId(/^worth-card-(weak_fund|band_drop|underperforming|high_expense|concentration)$/);
  expect(cards).toHaveLength(3);
  expect(cards.map(el => el.dataset.testid)).toEqual(["worth-card-band_drop", "worth-card-weak_fund", "worth-card-concentration"]);
  expect(within(cards[0]).getByTestId("worth-card-drop-line")).toBeInTheDocument();
  expect(within(cards[1]).getByTestId("worth-card-reason")).toBeInTheDocument();
});
it.each(["worth_weak_v2", "worth_band_drop"])("%s_uses_only_payload_and_allowed_card_copy", (name) => {
  const data = show(name);
  const card = screen.getByTestId(`worth-card-${data.kind}`);
  const allowed = new Set([
    `${data.scheme_name} scores Weak`, `${data.scheme_name} moved down a band`,
    "Open fund", "Performance", "Band change", `Score: ${data.evidence.band}`,
    ...Object.values(data.evidence).filter((v): v is string => typeof v === "string"),
    String(data.evidence.score).replace(/\.0$/, ""),
  ]);
  const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent?.trim();
    if (text) expect(allowed.has(text), `Unapproved text: ${text}`).toBe(true);
  }
});
