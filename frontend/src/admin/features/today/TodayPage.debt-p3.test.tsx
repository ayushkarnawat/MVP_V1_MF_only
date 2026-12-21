import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { MemoryRouter } from "react-router";
import { TodayPage } from "./TodayPage";
import { todayDebt } from "./debtFixtures";

afterEach(cleanup);

it("TodayDebtLines shows the provider lines and their links (debt-admin-today-line)", () => {
  render(<MemoryRouter><TodayPage initialData={todayDebt} nowIso={todayDebt.generated_at} /></MemoryRouter>);
  const lines = screen.getAllByTestId("debt-admin-today-line");
  const expected = todayDebt.needs_a_person.lines.filter(line =>
    ["Debt files", "Risk-free series", "Fund classes"].includes(line.kind_label),
  );
  expect(lines).toHaveLength(expected.length);
  for (const line of expected) {
    const row = lines.find(element => element.textContent?.includes(line.text));
    expect(row).toBeDefined();
    expect(within(row!).getByRole("link", { name: line.link_label })).toHaveAttribute("href", line.link);
  }
});
