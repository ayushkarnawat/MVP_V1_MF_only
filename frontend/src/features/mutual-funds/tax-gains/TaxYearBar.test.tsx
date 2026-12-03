import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { TaxYearBar } from "./TaxYearBar";
import { report } from "../fixtures/taxGainsFixtures";
import { expectInteractivity } from "../testing";
it("shows the reviewed rule version and delegates report/year actions", () => {
  const onYearChange = vi.fn(); const onCreateReport = vi.fn();
  const { container } = render(<TaxYearBar data={report.data} onYearChange={onYearChange} onCreateReport={onCreateReport} />);
  expect(screen.getByTestId("mf-tg-rules")).toHaveTextContent("Rules v2026.1 · CA reviewed");
  fireEvent.change(screen.getByTestId("mf-tg-year"), { target: { value: "2026-27" } }); expect(onYearChange).toHaveBeenCalledWith("2026-27");
  fireEvent.click(screen.getByTestId("mf-tg-create-report")); expect(onCreateReport).toHaveBeenCalledOnce(); expectInteractivity(container);
});
