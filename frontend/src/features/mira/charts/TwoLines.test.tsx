import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { TwoLines } from "./TwoLines";

describe("TwoLines", () => {
  it("the two lines are told apart without colour", () => {
    const { container } = render(
      <TwoLines
        plain="Two lines from 2019 to 2026. The you who did nothing ends a little higher."
        points={[
          { x: "2019", y: "0", y2: "0" },
          { x: "2020 Q3", y: "27", y2: "34", label: "You stopped here", tone: "down" },
          { x: "Today", y: "164", y2: "185", label: "Did nothing, ₹22,84,000", amount: "You, ₹21,60,000" },
        ]}
      />,
    );

    const svg = screen.getByRole("img", {
      name: "Two lines from 2019 to 2026. The you who did nothing ends a little higher.",
    });
    const paths = svg.querySelectorAll("path");
    expect(paths).toHaveLength(2);
    expect(paths[0]).toHaveAttribute("stroke-dasharray", "6 5");
    expect(paths[1]).not.toHaveAttribute("stroke-dasharray");

    expect(container.querySelector(".mira-crl .mira-da")).toBeInTheDocument();
    expect(screen.getByText("Did nothing, ₹22,84,000")).toBeInTheDocument();
    expect(screen.getByText("You, ₹21,60,000")).toBeInTheDocument();
  });

  it("a missing value is left out, not drawn as 0 or as the other line", () => {
    const { container } = render(
      <TwoLines plain="p" points={[{ x: "a", y: "100", y2: "110" }, { x: "b", y: "120" }, { x: "c", y: "140", y2: "150" }]} />,
    );
    const [dashed, solid] = [...container.querySelectorAll("path")].map(p => p.getAttribute("d") ?? "");
    expect(dashed.match(/[ML]/g)).toHaveLength(2);
    expect(solid.match(/[ML]/g)).toHaveLength(3);
    expect(solid.startsWith("M4 206")).toBe(true);   // the lowest value sits at the bottom, so 0 is not in the scale
  });
});
