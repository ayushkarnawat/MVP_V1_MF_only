import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { PriceSourceLine } from "./PriceSourceLine";

it("opens and closes the V5 price source sheet with the supplied quote", () => {
  render(<PriceSourceLine quote={{ price_per_g: "15500", as_of: "2026-09-30", inputs_count: 14, spread_pct: "0.21", low_confidence: true }} />);
  const trigger = screen.getByRole("button", { name: /Prices.*30 Sep 2026.*Unifolio gold rate/ });
  expect(trigger).toHaveAttribute("aria-expanded", "false");
  trigger.focus();
  fireEvent.click(trigger);
  const sheet = screen.getByRole("dialog", { name: "Unifolio gold rate · 999" });
  expect(within(sheet).getByText("₹15,500 / g")).toBeInTheDocument();
  expect(within(sheet).getByText("14")).toBeInTheDocument();
  expect(within(sheet).getByText("0.21%")).toBeInTheDocument();
  expect(sheet).toHaveTextContent("Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ.");
  expect(sheet.textContent).not.toMatch(/IBJA/);
  fireEvent.keyDown(window, { key: "Escape" });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(trigger).toHaveFocus();
});
