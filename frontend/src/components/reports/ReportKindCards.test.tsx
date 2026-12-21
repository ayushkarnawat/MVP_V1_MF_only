import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ReportKindCards } from "./ReportKindCards";

it("RX7 explains where all three kinds of reports are made", () => {
  render(<ReportKindCards />);
  const cards = screen.getAllByTestId("mf-rp-kind-card");
  expect(cards).toHaveLength(3);
  const expected = [
    ["Capital Gains & Tax Report", "Made from Tax & Gains › Create report"],
    ["Journal notes", "Made from Journal › Export notes"],
    ["What-If result", "Made from What-If › Save as report"],
  ];
  expected.forEach(([title, detail], index) => {
    expect(cards[index]).toHaveTextContent(title);
    expect(cards[index]).toHaveTextContent(detail);
  });
});
