import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { expectInteractivity } from "../testing";
import { XrayHero } from "./XrayHero";
import { fxEquityDefault } from "./fixtures/xrayFixtures";

it("shows exact hero copy, directional chip tokens and the marked switch", () => {
  const onModeChange = vi.fn();
  const { container } = render(<XrayHero xray={fxEquityDefault} mode="funds" onModeChange={onModeChange} />);
  expect(screen.getByTestId("mf-xr-hero-eyebrow")).toHaveTextContent("What moved in your top funds · October → November 2026 disclosures");
  expect(screen.getByText("of your whole portfolio")).toBeInTheDocument();
  const chips = screen.getAllByTestId("mf-xr-chip");
  expect(chips.map(chip => chip.textContent)).toEqual([expect.stringContaining("Bharti Airtel"), expect.stringContaining("Larsen & Toubro"), expect.stringContaining("Infosys")]);
  expect(within(chips[0]).getByText("1.0%").getAttribute("style")).toContain("var(--pos");
  expect(within(chips[2]).getByText("3.0%").getAttribute("style")).toContain("var(--warn");
  expect(screen.getByTestId("mf-xr-hero-switch")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-switch-funds")).toHaveTextContent("Fund by fund");
  expect(screen.getByTestId("mf-xr-switch-exposure")).toHaveTextContent("Your exposure");
  fireEvent.click(screen.getByTestId("mf-xr-switch-exposure"));
  expect(onModeChange).toHaveBeenCalledWith("exposure");
  expectInteractivity(container);
});
