import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { AddDataMenu } from "./AddDataMenu";
import { paths } from "./nav/paths";
import { TestScopeProvider } from "./testing";
import { buildRegistry, withAssetFlags } from "./registry/buildRegistry";
import { RegistryContext } from "./registry/RegistryContext";
import { goldCopy } from "../features/gold/goldCopy";
import { realEstateCopy } from "../features/real-estate/realEstateCopy";
afterEach(cleanup);
function Location() { const location = useLocation(); return <output>{location.pathname + location.search}</output>; }
it.each([[goldCopy.add, paths.goldAdd()], [realEstateCopy.add, paths.realEstateAdd()]])("routes %s using the existing add path and preserves scope", (label, path) => {
  render(<MemoryRouter><TestScopeProvider scope={{ viewMode: "member", memberId: "test-member" }}><AddDataMenu /><Location /></TestScopeProvider></MemoryRouter>);
  const summary = screen.getByText("+ Add data");
  summary.closest("details")!.open = true;
  fireEvent.click(screen.getByRole("link", { name: label }));
  expect(screen.getByText(path + "?member=test-member")).toBeInTheDocument();
});
it("preserves the existing mutual fund import flow", () => {
  const openImport = vi.fn();
  render(<MemoryRouter><TestScopeProvider openImport={openImport}><AddDataMenu /></TestScopeProvider></MemoryRouter>);
  screen.getByText("+ Add data").closest("details")!.open = true;
  fireEvent.click(screen.getByRole("link", { name: "Mutual fund statement" }));
  expect(openImport).toHaveBeenCalledWith(undefined);
});
it("hides disabled asset items using the sidebar registry", () => {
  render(<MemoryRouter><RegistryContext.Provider value={withAssetFlags(buildRegistry(), { gold: false, real_estate: false })}><TestScopeProvider><AddDataMenu /></TestScopeProvider></RegistryContext.Provider></MemoryRouter>);
  expect(screen.getByRole("list", { hidden: true })).toHaveClass("[&>li:nth-child(2)]:hidden", "[&>li:nth-child(3)]:hidden");
});
