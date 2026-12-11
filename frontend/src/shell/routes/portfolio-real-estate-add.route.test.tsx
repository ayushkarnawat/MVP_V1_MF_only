import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { paths } from "../nav/paths";
import { buildRegistry, validateRegistry } from "../registry/buildRegistry";
import RealEstateDashboardRoute from "../../features/real-estate/RealEstateDashboardRoute";
import type { ComponentProps } from "react";
import type { RealEstateDashboardPage } from "../../features/real-estate/RealEstateDashboardPage";
import family from "../../features/real-estate/fixtures/re_dashboard_family.json";
import consent from "../../features/assets-shared/consent_state.json";
import route from "./portfolio-real-estate-add.route";

vi.mock("../../features/assets-shared/hooks", () => ({ useAssetConsent: () => ({ status: "ready", data: { ...consent, accepted: true } }) }));
vi.mock("../../features/real-estate/hooks", () => ({ useRealEstateDashboard: () => ({ status: "ready", data: family }) }));
vi.mock("../../features/real-estate/RealEstateDashboardPage", () => ({ RealEstateDashboardPage: (props: ComponentProps<typeof RealEstateDashboardPage>) => <button onClick={props.onAddProperty}>add</button> }));
afterEach(cleanup);
it("registers the hidden add page with the existing title and lazy container", async () => {
  expect(route).toMatchObject({ id: "portfolio-real-estate-add", path: paths.realEstateAdd(), status: "live", scope: "family-or-member", section: null, title: "Add a property" });
  expect((await route.page!()).default).toBeTypeOf("function");
  expect(validateRegistry(buildRegistry())).toEqual([]);
});
it("opens the add route from the dashboard add callback", async () => {
  function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
  render(<MemoryRouter><RealEstateDashboardRoute /><Location /></MemoryRouter>); fireEvent.click(screen.getByText("add"));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(paths.realEstateAdd()));
});
