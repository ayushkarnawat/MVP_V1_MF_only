import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { debtNotCounted } from "../fixtures/debtHoldings";
import { NotCountedBanner } from "./NotCountedBanner";

it("names the fund and its last NAV date and links Why", () => {
  const onWhy = vi.fn();
  render(<NotCountedBanner funds={debtNotCounted()} onWhy={onWhy} />);
  const banner = within(screen.getByTestId("debt-not-counted-banner"));
  expect(banner.getByText("1 fund is not counted in your totals.")).toBeInTheDocument();
  expect(banner.getByText("Gamma FMP Series 144 has no price. Last NAV 14 Mar 2023.")).toBeInTheDocument();
  fireEvent.click(banner.getByRole("button", { name: "Why?" }));
  expect(onWhy).toHaveBeenCalledOnce();
});
