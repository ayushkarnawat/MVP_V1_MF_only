import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "../../../shell/testing";
import { report } from "../fixtures/taxGainsFixtures";
import { TaxGainsHost } from "./TaxGainsHost";
import { getTaxGains } from "./taxGainsApi";

vi.mock("./taxGainsApi", () => ({ getTaxGains: vi.fn() }));
vi.mock("../frame/MutualFundsFrame", () => ({ MutualFundsFrame: ({ children }: { children: React.ReactNode }) => children }));

it("shows the report hint on the first successful visit only", async () => {
  localStorage.clear();
  vi.mocked(getTaxGains).mockResolvedValue(report.data);
  const first = renderInShell(<TaxGainsHost />);
  expect(await screen.findByTestId("mf-tg-hint")).toBeInTheDocument();
  first.unmount();
  renderInShell(<TaxGainsHost />);
  await screen.findByTestId("mf-tg-create-report");
  expect(screen.queryByTestId("mf-tg-hint")).toBeNull();
});

it("loads real scoped data, retries errors and opens a report for the selected tax year", async () => {
  vi.mocked(getTaxGains).mockRejectedValueOnce(new Error("offline")).mockResolvedValue(report.data);
  renderInShell(<TaxGainsHost />, { scope: { members: [{ id: "m1", name: "Rahul" }] } });
  expect(screen.getByRole("status")).toHaveTextContent("Loading your gains…");
  await screen.findByText("We couldn't load your gains.");
  fireEvent.click(screen.getByText("Try again"));
  await waitFor(() => expect(getTaxGains).toHaveBeenLastCalledWith("m1"));
  fireEvent.click(await screen.findByTestId("mf-tg-create-report"));
  expect(screen.getByTestId("mf-rp-dialog")).toHaveTextContent("Create a Capital Gains & Tax Report");
});
