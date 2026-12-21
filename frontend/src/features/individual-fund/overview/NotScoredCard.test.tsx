import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { NotScoredCard } from "./NotScoredCard";

describe("NotScoredCard", () => {
  it("shows Not scored yet and the reason", () => {
    render(<NotScoredCard />);
    const card = screen.getByTestId("debt-fund-not-scored");
    expect(card).toHaveTextContent("Not scored yet.");
    expect(card).toHaveTextContent("Our score covers diversified equity funds for now; parts like P/E and benchmark capture do not apply to bonds. A debt score is planned.");
  });
});
