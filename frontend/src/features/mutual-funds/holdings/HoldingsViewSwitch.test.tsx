import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { expectInteractivity } from "../testing";
import { HoldingsViewSwitch } from "./HoldingsViewSwitch";

it("shows three marked options and the 9px New tag; exposes the active view", () => {
  const onViewChange = vi.fn();
  const { container, rerender } = render(<HoldingsViewSwitch view="by-fund" onViewChange={onViewChange} />);
  expect(screen.getByTestId("mf-hold-switch")).toBeInTheDocument();
  for (const [id, label] of [["by-fund", "By fund"], ["across", "Across your portfolio"], ["xray", "X-Ray"]]) {
    const option = screen.getByTestId(`mf-hold-switch-${id}`);
    expect(option).toHaveTextContent(label);
    expect(option).toHaveAttribute("aria-pressed", String(id === "by-fund"));
  }
  expect(screen.getByText("New")).toHaveStyle({ fontSize: "9px" });
  fireEvent.click(screen.getByTestId("mf-hold-switch-xray"));
  expect(onViewChange).toHaveBeenCalledWith("x-ray");
  rerender(<HoldingsViewSwitch view="across" onViewChange={onViewChange} />);
  expect(screen.getByTestId("mf-hold-switch-across")).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("mf-hold-switch-by-fund")).toHaveAttribute("aria-pressed", "false");
  fireEvent.click(screen.getByTestId("mf-hold-switch-across"));
  expect(onViewChange).toHaveBeenLastCalledWith("across");
  fireEvent.click(screen.getByTestId("mf-hold-switch-by-fund"));
  expect(onViewChange).toHaveBeenLastCalledWith("by-fund");
  expectInteractivity(container);
});
