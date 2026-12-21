import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { FamilyCards } from "./FamilyCards";

afterEach(cleanup);

it("member_with_zero_value_and_unique_pan_stays_visible", () => {
  render(
    <FamilyCards
      members={[
        { id: "m-1", name: "Rohan Kulkarni", value: "500000", percentage: "100.0" },
        { id: "m-2", name: "Priya Kulkarni", value: "0", percentage: "0.0" },
      ]}
      onSelectMember={vi.fn()}
    />,
  );
  expect(screen.getByTestId("family-row-m-1")).toBeInTheDocument();
  expect(screen.getByTestId("family-row-m-2")).toBeInTheDocument();
  expect(screen.getByText("Priya Kulkarni")).toBeInTheDocument();
});
