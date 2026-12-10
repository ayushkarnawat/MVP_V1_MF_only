import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import { AddDataMenuItems } from "./AddDataMenuItems";
import { paths } from "./nav/paths";
import { assetsSharedCopy } from "../features/assets-shared/assetsSharedCopy";

it("Add data menu lists gold and property (S4)", () => {
  for (const memberId of [undefined, "synthetic-member"]) {
    const view = render(<MemoryRouter><ul><AddDataMenuItems memberId={memberId} /></ul></MemoryRouter>);
    const suffix = memberId ? `?member=${encodeURIComponent(memberId)}` : "";
    expect(screen.getAllByRole("listitem")).toHaveLength(4);
    for (const [label, href] of [["Mutual fund statement", paths.import(memberId)], ["Add gold", paths.gold() + "/add" + suffix], ["Add property", paths.realEstate() + "/add" + suffix]]) {
      expect(screen.getByRole("link", { name: label })).toHaveAttribute("href", href);
    }
    const demat = within(screen.getByText("Demat statement").closest("li")!);
    expect(demat.getByText(assetsSharedCopy.soon)).toBeInTheDocument();
    expect(demat.queryByRole("link")).not.toBeInTheDocument();
    view.unmount();
  }
});
