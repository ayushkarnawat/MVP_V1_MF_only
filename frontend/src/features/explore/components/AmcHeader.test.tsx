import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { paths } from "@/shell/nav/paths";
import { formatPercent } from "@/lib/format";
import { exploreCopy as copy } from "../exploreCopy";
import fixture from "../fixtures/amcs_meridian.json";
import type { AmcHeaderProps } from "./AmcHeader.props";
import { AmcHeader } from "./AmcHeader";
afterEach(cleanup);
function mount(extra: Partial<AmcHeaderProps> = {}) {
 const row = fixture.rows[0];
 const props: AmcHeaderProps = { name: row.name, fundCount: row.fund_count, plan: "direct", onPlan: vi.fn(), asOf: fixture.as_of, totalAum: row.total_aum, averageRet3y: row.average_ret_3y, ...extra };
 render(<MemoryRouter><AmcHeader {...props} /></MemoryRouter>); return props;
}
it("shows the directory name, breadcrumb, subline and both statistics", () => {
 const props = mount();
 expect(screen.getByTestId("ex-amc-name")).toHaveTextContent(props.name);
 expect(screen.getByRole("link", { name: copy.category.crumbRoot })).toHaveAttribute("href", paths.explore.root());
 expect(screen.getByTestId("ex-amc-subline")).toHaveTextContent(copy.category.subline.replace("{count}", "6").replace("{plan}", copy.category.planDirect).replace("{date}", "7 Dec 2026"));
 // aum is rupees lakh (AMFI AAUM as stored): L Cr = value / 1e7, Cr = value / 100.
 expect(screen.getByTestId("ex-amc-stats")).toHaveTextContent(copy.amc.statsLine.replace("{count}", "6").replace("{total}", "4,10,000"));
 expect(screen.getByTestId("ex-amc-stats")).toHaveTextContent(copy.amc.statsAvg.replace("{pct}", formatPercent(props.averageRet3y)));
});
it("exposes the Regular segment and reports a plan change", () => {
 const props = mount(); fireEvent.click(screen.getByRole("button", { name: copy.category.planRegular }));
 expect(props.onPlan).toHaveBeenCalledWith("regular");
});
it("shows Regular as the pressed plan", () => {
 mount({ plan: "regular" });
 expect(screen.getByRole("button", { name: copy.category.planRegular })).toHaveAttribute("aria-pressed", "true");
 expect(screen.getByRole("button", { name: copy.category.planDirect })).toHaveAttribute("aria-pressed", "false");
});
it("hides each missing statistic independently without replacing it with zero", () => {
 const first = mount({ totalAum: null });
 expect(screen.getByTestId("ex-amc-stats")).toHaveTextContent(copy.amc.statsAvg.replace("{pct}", formatPercent(first.averageRet3y)));
 expect(screen.getByTestId("ex-amc-stats")).not.toHaveTextContent("AUM"); cleanup();
 mount({ averageRet3y: null });
 expect(screen.getByTestId("ex-amc-stats")).not.toHaveTextContent("Avg."); cleanup();
 mount({ totalAum: null, averageRet3y: null });
 expect(screen.queryByTestId("ex-amc-stats")).not.toBeInTheDocument();
});
