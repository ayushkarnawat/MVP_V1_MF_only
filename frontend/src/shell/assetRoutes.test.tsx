import { render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { expect, it, vi } from "vitest";
import { ShellRoutes } from "./ShellRoot";
import { buildRegistry, withAssetFlags } from "./registry/buildRegistry";
import { paths } from "./nav/paths";
import { renderInShell } from "./testing";
import { RegistryContext } from "./registry/RegistryContext";
import { Sidebar } from "./layout/Sidebar";

const auth = vi.hoisted(() => ({ me: { user_id: "synthetic-user", flags: {} as Record<string, boolean> } }));
vi.mock("../features/auth/AuthContext", () => ({ useAuth: () => auth, useOptionalAuth: () => auth }));
function Location() { return <output data-testid="asset-location">{useLocation().pathname}</output>; }

it.each([["gold", "portfolio-gold", paths.gold()], ["real_estate", "portfolio-real-estate", paths.realEstate()]] as const)(
  "routes are flag-aware: %s route unreachable with flag off", async (flag, id, path) => {
    auth.me.flags = { [flag]: false };
    const page = vi.fn(async () => ({ default: () => <h1>Private asset dashboard</h1> }));
    const routes = buildRegistry().map(route => route.id === id ? { ...route, status: "live" as const, page } : route.id === "portfolio" ? { ...route, page: async () => ({ default: () => <h1>Investments</h1> }) } : route);
    const view = renderInShell(<><ShellRoutes routes={routes} /><Location /></>, { path, routes });
    await waitFor(() => expect(screen.getByTestId("asset-location").textContent).toBe(paths.portfolio()));
    expect(page).not.toHaveBeenCalled();
    auth.me.flags = { [flag]: true };
    view.unmount();
    renderInShell(<ShellRoutes routes={routes} />, { path, routes });
    expect(await screen.findByRole("heading", { name: "Private asset dashboard" })).toBeInTheDocument();
    expect(page).toHaveBeenCalledOnce();
  },
);

it("keeps off sidebar rows disabled with Soon and enables only the flagged row", () => {
  const renderSidebar = (gold: boolean) => render(<MemoryRouter><RegistryContext.Provider value={withAssetFlags(buildRegistry(), { gold, real_estate: false })}><Sidebar pathname={paths.portfolio()} /></RegistryContext.Provider></MemoryRouter>);
  const view = renderSidebar(false);
  const goldRow = screen.getByText("Gold").closest("li")!;
  expect(within(goldRow).getByRole("link")).toHaveAttribute("aria-disabled", "true");
  expect(within(goldRow).getByText("Soon")).toBeInTheDocument();
  view.unmount();
  renderSidebar(true);
  const liveRow = screen.getByText("Gold").closest("li")!;
  expect(within(liveRow).getByRole("link")).toHaveAttribute("href", paths.gold());
  expect(within(liveRow).queryByText("Soon")).not.toBeInTheDocument();
  expect(within(screen.getByText("Real Estate").closest("li")!).getByText("Soon")).toBeInTheDocument();
});

it("does not mutate the registry and leaves other routes unchanged", () => {
  const routes = buildRegistry();
  const result = withAssetFlags(routes, { gold: false });
  expect(routes.find(route => route.id === "portfolio-gold")?.status).toBe("live");
  expect(result.find(route => route.id === "portfolio-gold")?.status).toBe("placeholder");
  expect(result.find(route => route.id === "home")).toBe(routes.find(route => route.id === "home"));
});


it("revoking a flag removes an already-mounted asset page", async () => {
  auth.me.flags = { gold: true };
  const routes = buildRegistry().map(route => route.id === "portfolio-gold"
    ? { ...route, page: async () => ({ default: () => <h1>Visible gold</h1> }) }
    : route.id === "portfolio" ? { ...route, page: async () => ({ default: () => <h1>Investments</h1> }) } : route);
  const ui = <><ShellRoutes routes={routes} /><Location /></>;
  const view = renderInShell(ui, { path: paths.gold(), routes });
  expect(await screen.findByRole("heading", { name: "Visible gold" })).toBeInTheDocument();
  auth.me.flags = { gold: false };
  view.rerender(<><ShellRoutes routes={routes} /><Location /></>);
  await waitFor(() => expect(screen.getByTestId("asset-location").textContent).toBe(paths.portfolio()));
  expect(screen.queryByRole("heading", { name: "Visible gold" })).not.toBeInTheDocument();
});

it("hides Data sources from users with neither asset flag and keeps it for either flag", () => {
  const routes = buildRegistry();
  expect(routes.find(route => route.id === "profile-data-sources")?.status).toBe("live");
  const off = withAssetFlags(routes, { gold: false, real_estate: false }).find(route => route.id === "profile-data-sources");
  expect(off).toMatchObject({ status: "placeholder", redirectTo: paths.profile() });
  expect(off?.page).toBeUndefined();
  for (const flags of [{ gold: true, real_estate: false }, { gold: false, real_estate: true }]) {
    expect(withAssetFlags(routes, flags).find(route => route.id === "profile-data-sources")?.status).toBe("live");
  }
});
