import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { TaxGainsPage } from "./TaxGainsPage";
import { report, createReportHint } from "../fixtures/taxGainsFixtures";
import { getTaxGains } from "./taxGainsApi";
import { expectInteractivity } from "../testing";
vi.mock("./taxGainsApi", () => ({ getTaxGains: vi.fn(), getTaxYears: vi.fn().mockResolvedValue(["2026-27"]) }));
it("RX/3 opens the report dialog and year changes fetch the selected family scope", async () => {
  vi.mocked(getTaxGains).mockResolvedValue(report.data);
  const { container } = render(<TaxGainsPage {...createReportHint} />);
  fireEvent.click(screen.getByTestId("mf-tg-create-report")); expect(screen.getByTestId("mf-rp-dialog")).toBeInTheDocument();
  fireEvent.change(screen.getByTestId("mf-tg-year"), { target: { value: "2026-27" } });
  await vi.waitFor(() => expect(getTaxGains).toHaveBeenCalledWith("family", "2026-27")); expectInteractivity(container);
});
it("announces loading and retries a failed read with approved copy", () => {
  const onRetry = vi.fn(); const { rerender } = render(<TaxGainsPage {...report} status="loading" />);
  expect(screen.getByRole("status")).toHaveTextContent("Loading your gains…");
  rerender(<TaxGainsPage {...report} status="error" onRetry={onRetry} />);
  expect(screen.getByRole("alert")).toHaveTextContent("We couldn't load your gains.");
  fireEvent.click(screen.getByRole("button", { name: "Try again" })); expect(onRetry).toHaveBeenCalledOnce();
});
