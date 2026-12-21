import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreNewsCopy as copy } from "../exploreCopy";
import golden from "../fixtures/updates.json";
import { fundUpdatesSchema } from "../types";
import type { FundUpdates } from "../types";
import { UpdatesList, linkKind } from "./UpdatesList";

function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function fixture(patch: (value: FundUpdates) => void = () => {}) {
  const value = structuredClone(golden) as FundUpdates;
  patch(value);
  return checked(fundUpdatesSchema, value) as FundUpdates;
}
const ID = golden.scheme_id;
beforeEach(() => { vi.spyOn(api, "getFundUpdates").mockResolvedValue(fixture()); });
afterEach(() => vi.restoreAllMocks());
async function ready(value = fixture()) {
  vi.mocked(api.getFundUpdates).mockResolvedValue(value);
  const view = renderInShell(<UpdatesList schemeId={ID} />);
  await screen.findAllByTestId("ex-news-item");
  return view;
}

it("requests all updates with the scheme id and cancellation signal", async () => {
  await ready();
  expect(vi.mocked(api.getFundUpdates).mock.calls[0]).toEqual([ID, undefined, expect.any(AbortSignal)]);
});

it("names the filter group and orders its six chips with All pressed", async () => {
  await ready();
  const group = screen.getByRole("group", { name: (n: string) => n === copy.filtersLabel });
  expect(group).toBe(screen.getByTestId("ex-news-filters"));
  const chips = within(group).getAllByTestId("ex-news-chip");
  expect(chips.map(chip => chip.getAttribute("data-kind"))).toEqual(Object.keys(copy.chips));
  for (const [index, [kind, label]] of Object.entries(copy.chips).entries()) {
    expect(within(group).getByRole("button", { name: (n: string) => n === label })).toBe(chips[index]);
    expect(chips[index]).toHaveAttribute("aria-pressed", String(kind === "all"));
  }
  expect(within(group).queryByRole("button", { name: (n: string) => n === "Cost" || n === copy.kindLabels.other })).toBeNull();
});

it("does not request an empty kind when its disabled chip is pressed", async () => {
  await ready();
  const chip = screen.getByRole("button", { name: (n: string) => n === copy.chips.strategy });
  expect(chip).toHaveAttribute("aria-disabled", "true");
  const before = vi.mocked(api.getFundUpdates).mock.calls.length;
  fireEvent.click(chip);
  expect(api.getFundUpdates).toHaveBeenCalledTimes(before);
});

it("keeps all ten items and their exact headlines in API order with official words only where sent", async () => {
  await ready();
  const items = screen.getAllByTestId("ex-news-item");
  expect(items).toHaveLength(10);
  for (const [index, item] of fixture().items.entries()) {
    const row = within(items[index]);
    expect(items[index]).toHaveAttribute("data-kind", item.kind);
    expect(items[index]).toHaveAttribute("data-origin", item.origin);
    expect(row.getByTestId("ex-news-kind").textContent).toBe(copy.kindLabels[item.kind]);
    expect(row.getByTestId("ex-news-headline").textContent).toBe(item.headline);
    if (item.official) expect(row.getByTestId("ex-news-official").textContent).toBe(copy.official);
    else expect(row.queryByTestId("ex-news-official")).toBeNull();
  }
  expect(screen.getAllByTestId("ex-news-official")).toHaveLength(2);
});

it("links a news headline to its source in a safe new tab with the source and date", async () => {
  await ready();
  const item = fixture().items[0];
  const row = within(screen.getAllByTestId("ex-news-item")[0]);
  expect(row.getByTestId("ex-news-meta").textContent).toBe(fill(copy.meta, { source: "Business Page", date: formatDate("2026-11-25") }));
  const link = row.getByRole("link", { name: (n: string) => n === fill(copy.readName, { headline: item.headline }) });
  expect(link).toBe(row.getByTestId("ex-news-read"));
  expect(link.textContent).toBe(copy.read);
  expect(link).toHaveAttribute("href", item.url);
  expect(link).toHaveAttribute("target", "_blank");
  expect(link.getAttribute("rel")?.split(/\s+/)).toContain("noopener");
});

it("uses the supplied source and date for our own updates without a read link", async () => {
  await ready();
  const rows = screen.getAllByTestId("ex-news-item");
  for (const [index, item] of fixture().items.entries()) {
    if (item.origin !== "unifolio") continue;
    const row = within(rows[index]);
    expect(row.getByTestId("ex-news-meta").textContent).toBe(fill(copy.meta, { source: item.source_label, date: formatDate(item.occurred_on) }));
    expect(row.queryByTestId("ex-news-read")).toBeNull();
  }
});

it("requests Portfolio from the server then requests All without a kind", async () => {
  await ready();
  const filtered = fixture(value => { value.kind = "portfolio"; value.items = value.items.filter(item => item.kind === "portfolio"); });
  vi.mocked(api.getFundUpdates).mockResolvedValueOnce(filtered);
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.chips.portfolio }));
  await waitFor(() => expect(api.getFundUpdates).toHaveBeenLastCalledWith(ID, "portfolio", expect.any(AbortSignal)));
  await waitFor(() => expect(screen.getByRole("button", { name: (n: string) => n === copy.chips.portfolio })).toHaveAttribute("aria-pressed", "true"));
  await waitFor(() => expect(screen.getAllByTestId("ex-news-item")).toHaveLength(filtered.items.length));
  expect(screen.getAllByTestId("ex-news-headline").map(node => node.textContent)).toEqual(filtered.items.map(item => item.headline));
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.chips.all }));
  await waitFor(() => expect(api.getFundUpdates).toHaveBeenLastCalledWith(ID, undefined, expect.any(AbortSignal)));
  await waitFor(() => expect(screen.getAllByTestId("ex-news-item")).toHaveLength(10));
});

it("explains an empty filtered answer while keeping the chips", async () => {
  vi.mocked(api.getFundUpdates).mockResolvedValue(fixture(value => { value.kind = "flows"; value.items = []; }));
  renderInShell(<UpdatesList schemeId={ID} />);
  expect((await screen.findByTestId("ex-news-empty")).textContent).toBe(fill(copy.filteredEmpty, { kind: copy.kindLabels.flows }));
  expect(screen.getByTestId("ex-news-filters")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-news-item")).toBeNull();
});

it("explains no updates in twelve months without showing filters", async () => {
  vi.mocked(api.getFundUpdates).mockResolvedValue(checked(fundUpdatesSchema, { status: "unavailable", reason: "no_updates" }));
  renderInShell(<UpdatesList schemeId={ID} />);
  expect((await screen.findByTestId("ex-news-unavailable")).textContent).toBe(copy.noUpdates);
  expect(screen.queryByTestId("ex-news-filters")).toBeNull();
  expect(screen.queryByTestId("ex-news-item")).toBeNull();
});

it("expresses kinds and official status in words and never uses tone without text", async () => {
  await ready();
  for (const kind of screen.getAllByTestId("ex-news-kind")) expect(kind.textContent?.trim()).toBeTruthy();
  for (const marker of screen.getAllByTestId("ex-news-official")) expect(marker.textContent).toBe(copy.official);
  for (const node of screen.getByTestId("ex-news-card").querySelectorAll("[data-tone]")) expect(node.textContent?.trim()).toBeTruthy();
});

it("keeps loading inside the section with no items and preserves its sibling", () => {
  vi.mocked(api.getFundUpdates).mockReturnValue(new Promise(() => {}));
  renderInShell(<><UpdatesList schemeId={ID} /><p data-testid="sibling" /></>);
  const loading = screen.getByTestId("ex-news-loading");
  expect(screen.getByTestId("ex-news-card")).toContainElement(loading);
  expect(loading.matches('[role="status"]') ? loading : within(loading).getByRole("status")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-news-item")).toBeNull();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("keeps failure inside the section and retries while preserving its sibling", async () => {
  vi.mocked(api.getFundUpdates).mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<><UpdatesList schemeId={ID} /><p data-testid="sibling" /></>);
  const error = await screen.findByTestId("ex-news-error");
  expect(screen.getByTestId("ex-news-card")).toContainElement(error);
  expect(error.matches('[role="alert"]') ? error : within(error).getByRole("alert")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-news-item")).toBeNull();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
  const before = vi.mocked(api.getFundUpdates).mock.calls.length;
  vi.mocked(api.getFundUpdates).mockResolvedValue(fixture());
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findAllByTestId("ex-news-item");
  expect(api.getFundUpdates).toHaveBeenCalledTimes(before + 1);
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("refetches when the scheme changes", async () => {
  const view = await ready();
  const next = "00000000-0000-0000-0000-000000000079";
  vi.mocked(api.getFundUpdates).mockResolvedValue(fixture(value => { value.scheme_id = next; }));
  view.rerender(<UpdatesList schemeId={next} />);
  await waitFor(() => expect(api.getFundUpdates).toHaveBeenLastCalledWith(next, undefined, expect.any(AbortSignal)));
});

it("shows no score or rank in news", async () => {
  await ready();
  const card = screen.getByTestId("ex-news-card");
  expect(card).not.toHaveTextContent(/\b(score|rank)\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});

it("news_item_with_url_opens_in_new_tab", async () => {
  await ready(fixture(value => {
    value.items = [
      {
        id: "n-1",
        origin: "news",
        kind: "portfolio",
        official: true,
        headline: "Nippon India Small Cap: monthly portfolio disclosed",
        code: null,
        facts: null,
        source_label: "AMC site",
        occurred_on: "2026-12-12",
        url: "https://example.com/disclosure",
      },
    ];
  }));
  const row = within(screen.getAllByTestId("ex-news-item")[0]);
  const link = row.getByRole("link", { name: fill(copy.readName, { headline: "Nippon India Small Cap: monthly portfolio disclosed" }) });
  expect(link).toHaveAttribute("href", "https://example.com/disclosure");
  expect(link).toHaveAttribute("target", "_blank");
  expect(link.getAttribute("rel")?.split(/\s+/)).toContain("noopener");
  expect(link.textContent).toBe("↗");
});

it("news_item_without_url_is_not_a_link", async () => {
  await ready(fixture(value => {
    value.items = [
      {
        id: "n-2",
        origin: "unifolio",
        kind: "regulatory",
        official: false,
        headline: "Disclosure notice, 12 Dec",
        code: null,
        facts: null,
        source_label: "Unifolio",
        occurred_on: "2026-12-12",
        url: null,
      },
    ];
  }));
  const row = within(screen.getAllByTestId("ex-news-item")[0]);
  expect(row.getByTestId("ex-news-headline")).toHaveTextContent("Disclosure notice, 12 Dec");
  expect(row.queryByRole("link")).toBeNull();
  expect(row.queryByTestId("ex-news-read")).toBeNull();
});

it("updates_item_internal_url_uses_router_link", async () => {
  const internalUrl = "/explore/funds/00000000-0000-0000-0000-000000000001?tab=portfolio";
  await ready(fixture(value => {
    value.items = [
      {
        id: "n-3",
        origin: "unifolio",
        kind: "portfolio",
        official: false,
        headline: "Monthly holdings updated",
        code: "month_published",
        facts: null,
        source_label: "Unifolio",
        occurred_on: "2026-12-12",
        url: internalUrl,
      },
    ];
  }));
  const row = within(screen.getAllByTestId("ex-news-item")[0]);
  const link = row.getByTestId("ex-news-read");
  expect(link).toHaveAttribute("href", internalUrl);
  expect(link).not.toHaveAttribute("target");
  expect(link).not.toHaveAttribute("rel");
});

it("source_row_opens_url_in_new_tab_with_arrow", async () => {
  await ready(
    fixture((value) => {
      value.items = [
        {
          ...value.items[0],
          url: "https://moneycontrol.com/article",
          link_kind: "source",
        },
      ];
    })
  );
  const row = within(screen.getAllByTestId("ex-news-item")[0]);
  const link = row.getByTestId("ex-news-read");
  expect(link).toHaveAttribute("href", "https://moneycontrol.com/article");
  expect(link).toHaveAttribute("target", "_blank");
  expect(link.getAttribute("rel")).toContain("noopener");
  expect(link).toHaveTextContent(copy.read);
});

it("fund_page_row_is_in_app_without_outward_arrow", async () => {
  await ready(
    fixture((value) => {
      value.items = [
        {
          ...value.items[0],
          url: `/explore/funds/${ID}?tab=portfolio`,
          link_kind: "fund_page",
        },
      ];
    })
  );
  const row = within(screen.getAllByTestId("ex-news-item")[0]);
  const link = row.getByTestId("ex-news-read");
  expect(link).toHaveAttribute("href", `/explore/funds/${ID}?tab=portfolio`);
  expect(link).not.toHaveAttribute("target");
  expect(link.textContent).not.toContain("↗");
});

it("none_row_is_not_clickable_and_has_no_arrow", async () => {
  await ready(
    fixture((value) => {
      value.items = [
        {
          ...value.items[0],
          url: null,
          link_kind: "none",
        },
      ];
    })
  );
  const li = screen.getAllByTestId("ex-news-item")[0];
  expect(li.className).not.toContain("hover:bg-");
  expect(within(li).queryByTestId("ex-news-read")).not.toBeInTheDocument();
  expect(li.textContent).not.toContain("↗");
});

it("kind_is_derived_from_url_when_field_missing", () => {
  expect(linkKind({ url: "https://example.com" })).toBe("source");
  expect(linkKind({ url: "/explore/funds/1" })).toBe("fund_page");
  expect(linkKind({ url: null })).toBe("none");
});
