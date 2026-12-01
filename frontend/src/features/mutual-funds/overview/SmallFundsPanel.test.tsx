import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { fullList } from "../fixtures/synopsis";
import { SmallFundsPanel } from "./SmallFundsPanel";
function panel() {
  const onClose = vi.fn(), onShow = vi.fn();
  render(<SmallFundsPanel items={fullList.data.small_holdings.items} total={fullList.data.small_holdings.total_value} fundCount={9} onClose={onClose} onShow={onShow} />);
  return { onClose, onShow };
}
it("full_list_exact_copy_and_ids", () => {
  panel(); expect(screen.getByTestId("mf-01-panel")).toBeInTheDocument();
  for (const value of ["Funds under 2% of your portfolio", "Fund", "Member", "Value", "Share", "3 of 9 funds", "For information only. A small holding is not good or bad in itself; the 2% line is the same for everyone.", "Show them in the funds table ↓"]) expect(screen.getByText(value, { exact: true })).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-01-panel-row")).toHaveLength(3);
  for (const value of ["Theta Small Cap Fund", "Zeta Liquid Fund", "Kappa Banking & PSU Debt Fund", "₹88,400", "₹61,300", "₹43,800", "Rahul", "Asha", "Priya", "1.8%", "1.3%", "0.9%"]) expect(screen.getByText(value, { exact: true })).toBeInTheDocument();
});
it("escape_and_x_close_the_panel", () => { const { onClose } = panel(); fireEvent.keyDown(document, { key: "Escape" }); expect(onClose).toHaveBeenCalledOnce(); fireEvent.click(screen.getByTestId("mf-01-panel-close")); expect(onClose).toHaveBeenCalledTimes(2); });
it("show_them_calls_the_page_scroll_action_and_closes", () => { const { onShow, onClose } = panel(); fireEvent.click(screen.getByTestId("mf-01-panel-show")); expect(onShow).toHaveBeenCalledOnce(); expect(onClose).toHaveBeenCalledOnce(); });
