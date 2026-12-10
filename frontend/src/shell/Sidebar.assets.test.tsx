import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { expect, it } from "vitest";
import { Sidebar } from "./layout/Sidebar";
import { buildRegistry, withAssetFlags } from "./registry/buildRegistry";
import { RegistryContext } from "./registry/RegistryContext";
import { paths } from "./nav/paths";
import { assetsSharedCopy } from "../features/assets-shared/assetsSharedCopy";

function Location() { return <output data-testid="asset-location">{useLocation().pathname}</output>; }

it('sidebar Gold and Real Estate rows live when flags on, "Soon" when off (S1)', () => {
  for (const flags of [{ gold: false, real_estate: false }, { gold: true, real_estate: false }, { gold: false, real_estate: true }, { gold: true, real_estate: true }]) {
    const view = render(<MemoryRouter initialEntries={[paths.portfolio()]}><RegistryContext.Provider value={withAssetFlags(buildRegistry(), flags)}><Sidebar pathname={paths.portfolio()} /></RegistryContext.Provider><Location /></MemoryRouter>);
    for (const [label, enabled, href] of [["Gold", flags.gold, paths.gold()], ["Real Estate", flags.real_estate, paths.realEstate()]] as const) {
      const link = screen.getByRole("link", { name: new RegExp(label) });
      const row = within(screen.getByText(label).closest("li")!);
      if (enabled) {
        expect(link).toHaveAttribute("href", href);
        expect(link).not.toHaveAttribute("aria-disabled", "true");
        expect(row.queryByText(assetsSharedCopy.soon)).not.toBeInTheDocument();
      } else {
        expect(link).toHaveAttribute("aria-disabled", "true");
        expect(row.getByText(assetsSharedCopy.soon)).toBeInTheDocument();
        fireEvent.click(link);
        expect(screen.getByTestId("asset-location")).toHaveTextContent(paths.portfolio());
      }
    }
    view.unmount();
  }
});
