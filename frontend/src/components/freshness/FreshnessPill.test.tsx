import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { fxAllCurrent, fxPriyaOutdated, fxTwoOutdated } from "@/lib/freshness/fixtures";
import { rowsInScope } from "@/lib/freshness/format";
import { FreshnessPill } from "./FreshnessPill";

describe("FreshnessPill", () => {
  it("shows_only_outdated_members_in_scope", () => {
    const view = render(<FreshnessPill rows={fxPriyaOutdated.rows} />);
    expect(screen.getByTestId("mf-fr-pill")).toHaveTextContent(/^Priya · 37 days old$/);
    view.rerender(<FreshnessPill rows={rowsInScope(fxPriyaOutdated.rows, { viewMode: "member", memberId: "rahul" })} />);
    expect(screen.queryByTestId("mf-fr-pill")).not.toBeInTheDocument();
    view.rerender(<FreshnessPill rows={fxAllCurrent.rows} />);
    expect(screen.queryByTestId("mf-fr-pill")).not.toBeInTheDocument();
  });
  it("shows_two_pills_for_two_outdated_members", () => {
    render(<FreshnessPill rows={fxTwoOutdated.rows} />);
    expect(screen.getAllByTestId("mf-fr-pill").map(pill => pill.textContent)).toEqual(["Priya · 37 days old", "Asha · 57 days old"]);
  });
});
