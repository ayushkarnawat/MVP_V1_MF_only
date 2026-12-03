import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { WhatIfPage } from "./WhatIfPage";
import { comparePdf, familyScope, sellStepBeacon, taxRuleMissing, recentPriceMissing, surchargeNotIncluded } from "../fixtures/whatIfFixtures";
import { DISCLAIMER_BANNER, STANDARD_LINE, WHAT_IF_COPY } from "./whatIfCopy";
import { expectInteractivity } from "../testing";
it.each([taxRuleMissing, recentPriceMissing])("shows the unavailable reason and hides comparison actions ($response.withheld.reason)", fixture => {
  render(<WhatIfPage {...fixture} step="compare" />);
  expect(screen.getByRole("alert")).toHaveTextContent(fixture.response.withheld!.text);
  expect(screen.queryByTestId("mf-wi-save-pdf")).toBeNull();
  expect(screen.queryByTestId("mf-wi-save-journal")).toBeNull();
});
it("keeps the surcharge note alongside the working comparison report action", () => {
  render(<WhatIfPage {...surchargeNotIncluded} />);
  expect(screen.getByTestId("mf-wi-surcharge-notice")).toHaveTextContent("Surcharge is not included.");
  fireEvent.click(screen.getByTestId("mf-wi-save-pdf"));
  expect(screen.getByTestId("mf-rp-whatif-drawer")).toBeInTheDocument();
});
it("opens the report drawer from the current comparison PDF button", () => {
  render(<WhatIfPage {...comparePdf} />);
  fireEvent.click(screen.getByTestId("mf-wi-save-pdf"));
  expect(screen.getByTestId("mf-rp-whatif-drawer")).toHaveTextContent("Save this result as a report");
});
it("asks for a member before rendering a sale in family scope", () => {
  render(<WhatIfPage {...familyScope} />);
  expect(screen.getByTestId("mf-wi-pick-member")).toBeInTheDocument(); expect(screen.queryByTestId("mf-wi-step-sell-body")).toBeNull();
});
it.each(["sell", "replace", "costs", "assumptions", "compare"] as const)("keeps the approved disclaimer on %s and offers no advice actions", step => {
  const { container } = render(<WhatIfPage {...comparePdf} step={step} />);
  expect(screen.getByText(DISCLAIMER_BANNER)).toBeInTheDocument(); expect(screen.getByText(STANDARD_LINE)).toBeInTheDocument();
  // The approved disclaimer and search explanation themselves use “recommendation”/“switch now”.
  const text = (container.textContent ?? "").replace(DISCLAIMER_BANNER, "").replace(WHAT_IF_COPY.searchExplanation, "").toLowerCase();
  for (const word of ["switch now", "recommend", "best fund", "top pick"]) expect(text).not.toContain(word);
  expectInteractivity(container);
});
it("saves the exact request once and navigates to the returned Journal link", async () => {
  const saveNote = vi.fn().mockResolvedValue({ note_id: "n1", link: "/portfolio/mutual-funds/journal?note=n1" }); const navigate = vi.fn();
  render(<WhatIfPage {...comparePdf} saveNote={saveNote} navigate={navigate} />);
  fireEvent.click(screen.getByTestId("mf-wi-save-journal"));
  await vi.waitFor(() => expect(navigate).toHaveBeenCalledWith("/portfolio/mutual-funds/journal?note=n1"));
  expect(saveNote).toHaveBeenCalledExactlyOnceWith({ request: comparePdf.request, as: "note" });
});
it("announces loading and an actionable error", () => {
  const onRetry = vi.fn(); const { rerender } = render(<WhatIfPage {...sellStepBeacon} status="loading" />);
  expect(screen.getByRole("status")).toHaveTextContent("Working it out…");
  rerender(<WhatIfPage {...sellStepBeacon} status="error" onRetry={onRetry} />);
  expect(screen.getByRole("alert")).toHaveTextContent("We couldn't work this out.");
  fireEvent.click(screen.getByRole("button", { name: "Try again" })); expect(onRetry).toHaveBeenCalledOnce();
});
