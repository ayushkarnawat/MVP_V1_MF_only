import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import { TryInWhatIfLink } from "./TryInWhatIfLink";

it("renders one exact What-If link for a not-held fund", () => {
  render(<MemoryRouter><TryInWhatIfLink schemeId="scheme" held={false} /></MemoryRouter>);
  expect(screen.getAllByRole("link")).toHaveLength(1);
  expect(screen.getByRole("link", { name: "Try in What-If" })).toHaveAttribute("href", "/portfolio/mutual-funds/what-if?buy=scheme");
  expect(screen.getByRole("link").textContent).toBe("Try in What-If");
  expect(screen.getAllByTestId("ex-whatif-link")).toHaveLength(1);
});
it("renders nothing for a held fund", () => {
  const { container } = render(<MemoryRouter><TryInWhatIfLink schemeId="scheme" held /></MemoryRouter>);
  expect(container).toBeEmptyDOMElement();
});
it("encodes an id needing encoding", () => {
  render(<MemoryRouter><TryInWhatIfLink schemeId="a/b" held={false} /></MemoryRouter>);
  expect(screen.getByRole("link")).toHaveAttribute("href", "/portfolio/mutual-funds/what-if?buy=a%2Fb");
});
it("uses facts-only link text", () => {
  render(<MemoryRouter><TryInWhatIfLink schemeId="scheme" held={false} /></MemoryRouter>);
  expect(screen.getByRole("link").textContent).not.toMatch(/buy|recommended|best/i);
});
