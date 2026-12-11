import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { paths } from "../nav/paths";
import { buildRegistry, validateRegistry, withAssetFlags } from "../registry/buildRegistry";
import RealEstateDashboardRoute from "../../features/real-estate/RealEstateDashboardRoute";
import route from "./portfolio-real-estate-property.route";

vi.mock("../../features/assets-shared/hooks", () => ({ useAssetConsent: () => ({ status: "ready", data: { accepted: true } }) }));
vi.mock("../../features/real-estate/hooks", () => ({ useRealEstateDashboard: () => ({ status: "ready", data: null }) }));
vi.mock("../../features/real-estate/RealEstateDashboardPage", () => ({ RealEstateDashboardPage: ({ onOpenProperty }: { onOpenProperty: (id: string) => void }) => <button onClick={() => onOpenProperty("test-property")}>Open</button> }));
afterEach(cleanup);

it("registers a lazy property detail route and encodes property ids", () => {
  expect(paths.property("a/b")).toBe("/portfolio/real-estate/properties/a%2Fb");
  expect(route).toMatchObject({ path: "/portfolio/real-estate/properties/:id", section: null, status: "live" });
  expect(route.page).toBeTypeOf("function");
  expect(validateRegistry(buildRegistry())).toEqual([]);
});
it("gates direct property links with the real estate flag", () => {
  expect(withAssetFlags([route], {}).at(0)).toMatchObject({ page: undefined, redirectTo: paths.portfolio() });
  expect(withAssetFlags([route], { real_estate: true }).at(0)?.page).toBe(route.page);
});
it("opens the property from its dashboard", () => {
  render(<MemoryRouter initialEntries={[paths.realEstate()]}><Routes>
    <Route path={paths.realEstate()} element={<RealEstateDashboardRoute />} />
    <Route path="/portfolio/real-estate/properties/:id" element={<h1>Property detail</h1>} />
  </Routes></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "Open" }));
  expect(screen.getByRole("heading", { name: "Property detail" })).toBeInTheDocument();
});
