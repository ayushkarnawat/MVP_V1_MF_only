import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { fixture } from "../fixtures";
import type gre from "../fixtures/home_allocation_gre.json";
import { formatRupees } from "../homeFormat";
import { Allocation } from "../sections/Allocation";
import type { AllocationResponse } from "../types";
import { AllocationClassDialog } from "./AllocationClassDialog";

type GreAllocation = AllocationResponse & Omit<typeof gre, keyof AllocationResponse>;
const allocation = () => fixture<GreAllocation>("home_allocation_gre");

function openFromHome(data: GreAllocation, key: string) {
  render(<Allocation status="data" data={data} scope={data.scope} onSelectMember={vi.fn()} onRetry={vi.fn()} />);
  expect(screen.getAllByTestId(/^legend-(?!soon)/)).toHaveLength(5);
  fireEvent.click(screen.getByTestId(`legend-${key}`));
  return screen.getByRole("dialog", { name: data.classes.find(row => row.key === key)!.label });
}

function expectGoldSources(dialog: HTMLElement, sources: Record<string, string>) {
  const view = within(dialog);
  expect(view.getByText("By source")).toBeInTheDocument();
  expect(view.getByText("By holding")).toBeInTheDocument();
  for (const [label, key] of [
    ["Gold module (SGB, ETF, physical)", "manual"],
    ["Gold Fund, from MF statement", "mf_folios"],
    ["Gold inside other funds (look-through)", "gold_inside_other_funds"],
  ]) {
    expect(view.getByText(label)).toBeInTheDocument();
    expect(view.getByText(formatRupees(sources[key]))).toBeInTheDocument();
  }
  expect(view.getByText("Gold Fund is counted once. It is not also in Mutual Funds here.")).toBeInTheDocument();
  expect(view.getByText("Look-through is approximate and updates monthly with fund disclosures.")).toBeInTheDocument();
}

describe("AllocationClassDialog: GRE sources (S3)", () => {
  it("opens Gold from Home, keeps five classes and passes the payload's source amounts", () => {
    const data = allocation();
    expectGoldSources(openFromHome(data, "gold"), data.by_source.gold);
  });

  it("reads the new bySource prop instead of hard-coding the mockup amounts", () => {
    const data = allocation();
    const bySource = { manual: "501.00", mf_folios: "402.00", gold_inside_other_funds: "107.00" };
    render(<AllocationClassDialog open row={data.classes.find(row => row.key === "gold")!} bySource={bySource} onClose={vi.fn()} />);
    expectGoldSources(screen.getByRole("dialog", { name: "Gold" }), bySource);
  });

  it("opens Real Estate from Home and forwards its own source breakdown", () => {
    const data = allocation();
    data.classes = data.classes.map(row => row.key === "real_estate"
      ? { ...row, value: "100.00", percentage: "1.92" }
      : row.key === "equity" ? { ...row, value: "2100.00", percentage: "40.29" } : row);
    data.by_source.equity.mutual_funds = "2100.00";
    data.by_source.real_estate.manual = "100.00";
    const dialog = openFromHome(data, "real_estate");
    expect(within(dialog).getByText("By source")).toBeInTheDocument();
    expect(within(dialog).getByText(formatRupees("100.00"))).toBeInTheDocument();
    expect(dialog).not.toHaveTextContent("Gold inside other funds (look-through)");
  });
});

describe("AllocationClassDialog: source labels and net property header", () => {
  it("labels every non-gold source and never leaves a blank label", () => {
    const data = allocation();
    const bySource = { mutual_funds: "10.00", manual: "20.00", quick_capture: "30.00", import: "40.00" };
    render(<AllocationClassDialog open row={data.classes.find(row => row.key === "equity")!} bySource={bySource} onClose={vi.fn()} />);
    const dialog = within(screen.getByRole("dialog"));
    for (const label of ["Mutual funds", "Added by you", "Quick entry", "Imported"]) expect(dialog.getByText(label)).toBeInTheDocument();
  });

  it("shows Real Estate net of loans in the header, not the gross class value", () => {
    const data = allocation();
    data.tracked_wealth = "1000.00";
    (data as { real_estate_net?: string }).real_estate_net = "500.00";
    data.by_source.real_estate = { manual: "500.00" };
    data.classes = data.classes.map(row => row.key === "real_estate" ? { ...row, value: "750.00", percentage: "75.00" } : row);
    const dialog = openFromHome(data, "real_estate");
    expect(dialog).toHaveTextContent(`${formatRupees("500.00")} · 50.0% of tracked wealth · net of loans`);
    expect(dialog).not.toHaveTextContent(formatRupees("750.00"));
  });
});
