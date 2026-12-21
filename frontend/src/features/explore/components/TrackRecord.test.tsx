import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { formatDate, formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import golden from "../fixtures/manager.json";
import { managerSchema } from "../types";
import { exploreManagerCopy as copy } from "../exploreCopy";
import { TrackRecord } from "./TrackRecord";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function ready() {
  const value = checked(managerSchema, structuredClone(golden));
  if (value.status !== "ready") throw new Error("Expected ready manager golden");
  return value;
}
function mount(value: unknown = structuredClone(golden)) {
  const data = checked(managerSchema, value);
  if (data.status !== "ready") throw new Error("Expected ready manager");
  return renderInShell(<TrackRecord records={data.managers[0].track_record} />);
}
it("H1 shows the ordered tenure chart with signed excess returns, years and a caption", () => {
  mount(); const figure = screen.getByTestId("ex-mgr-track"); expect(figure.tagName).toBe("FIGURE");
  expect(within(figure).getByText(copy.trackTitle)).toBeInTheDocument(); expect(within(figure).getByText(copy.trackSub)).toBeInTheDocument();
  expect(within(figure).getAllByRole("img", { name: (n: string) => n === copy.trackChartName })).toHaveLength(1);
  expect(figure.querySelector("figcaption")?.textContent).toBe(copy.trackCaption);
  const rows = within(figure).getAllByTestId("ex-mgr-track-row"); const records = ready().managers[0].track_record;
  expect(rows).toHaveLength(5); expect(rows.map(row => row.dataset.schemeId)).toEqual(records.map(record => record.scheme_id));
  records.forEach((record, index) => {
    const row = rows[index]; expect(within(row).getByText(record.category_label)).toBeInTheDocument();
    if (record.tenure_years === null) expect(row).not.toHaveAttribute("data-years");
    else expect(row).toHaveAttribute("data-years", record.tenure_years);
    if (record.is_this_fund) {
      expect(row).toHaveAttribute("data-this-fund", "true"); expect(within(row).getByText(copy.thisFund)).toBeInTheDocument();
    } else expect(row).not.toHaveAttribute("data-this-fund", "true");
    expect(within(row).getByTestId("ex-mgr-track-value").textContent).toBe(formatPercent(record.excess_pts, { digits: 1, signed: true }));
  });
  expect(figure).not.toHaveTextContent(/\b(score|rank)\b/i); expect(figure.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("H2 explains every known missing-return reason and leaves unknown reasons as a dash only", () => {
  const view = mount();
  const rows = screen.getAllByTestId("ex-mgr-track-row");
  for (const index of [2, 3, 4]) {
    const reason = golden.managers[0].track_record[index].reason as keyof typeof copy.trackReasons;
    expect(within(rows[index]).getByTestId("ex-mgr-track-value").textContent).toBe("—");
    expect(within(rows[index]).getByTestId("ex-mgr-track-reason").textContent).toBe(copy.trackReasons[reason]);
  }
  view.unmount();
  for (const reason of [...Object.keys(copy.trackReasons), "future_reason"]) {
    const value = ready(); Object.assign(value.managers[0].track_record[0], { excess_pts: null, fund_return_pct: null, benchmark_return_pct: null, reason });
    const next = mount(value); const row = within(screen.getAllByTestId("ex-mgr-track-row")[0]);
    expect(row.getByTestId("ex-mgr-track-value").textContent).toBe("—");
    if (reason in copy.trackReasons) expect(row.getByTestId("ex-mgr-track-reason").textContent).toBe(copy.trackReasons[reason as keyof typeof copy.trackReasons]);
    else { expect(row.queryByTestId("ex-mgr-track-reason")).not.toBeInTheDocument(); expect(screen.getAllByTestId("ex-mgr-track-row")[0]).not.toHaveTextContent(reason); }
    next.unmount();
  }
});
it("H3 labels a clipped measurement with the fixed history start date", () => {
  const value = ready(); Object.assign(value.managers[0].track_record[0], { window_clipped: true, window_start: "2023-01-02" }); mount(value);
  expect(screen.getByTestId("ex-mgr-track-clipped").textContent).toBe(fill(copy.clipped, { date: formatDate("2023-01-02") }));
});
it("H4 carries direction in text as well as colour", () => {
  mount();
  for (const value of screen.getAllByTestId("ex-mgr-track-value")) if (value.textContent !== "—") expect(value.textContent).toMatch(/^[+-]/);
  for (const element of screen.getByTestId("ex-mgr-track").querySelectorAll("[data-tone]")) expect(element.textContent).toMatch(/[+\-▲▼=≠]/);
});
