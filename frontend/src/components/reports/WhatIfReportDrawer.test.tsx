import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { createWhatIfReport } from "../../lib/reports/reportsApi";
import { comparePdf } from "../../features/mutual-funds/fixtures/whatIfFixtures";
import { WhatIfReportDrawer } from "./WhatIfReportDrawer";

vi.mock("../../lib/reports/reportsApi", () => ({ createWhatIfReport: vi.fn().mockResolvedValue({ job_id: "whatif-job", status: "preparing" }) }));

it("RX9 saves the comparison request and editable title as a report", async () => {
  render(<WhatIfReportDrawer open {...comparePdf} monthLabel="Nov 2026" onClose={vi.fn()} onCreated={vi.fn()} />);
  expect(screen.getByTestId("mf-rp-whatif-drawer")).toHaveAttribute("role", "dialog");
  expect(screen.getByTestId("mf-rp-name")).toHaveValue("What-If: Beacon → Crest + Delta, Nov 2026");
  expect(screen.getByText("Keep vs switch result and break-even (11.15%)")).toBeInTheDocument();
  fireEvent.change(screen.getByTestId("mf-rp-name"), { target: { value: "Rahul's November comparison" } });
  fireEvent.click(screen.getByRole("button", { name: "Save report" }));
  await waitFor(() => expect(createWhatIfReport).toHaveBeenCalledExactlyOnceWith(comparePdf.request, "Rahul's November comparison"));
});
