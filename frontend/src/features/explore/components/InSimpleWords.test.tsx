import { screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { exploreCopy, exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import { InSimpleWords } from "./InSimpleWords";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
const invests = "Invests in companies of any size.";
const objective = "Long-term capital growth.";
it("shows the category sentence, scheme objective and source", () => {
  renderInShell(<InSimpleWords invests={invests} objective={objective} />);
  expect(screen.getByRole("heading", { name: (n: string) => n === exploreCopy.fund.simpleWords })).toBeInTheDocument();
  expect(screen.getByText(invests)).toBeInTheDocument(); expect(screen.getByText(fill(copy.objectiveLine, { objective }))).toBeInTheDocument(); expect(screen.getByText(copy.sourceLine)).toBeInTheDocument();
});
it("shows either available sentence with its source", () => {
  for (const onlyInvests of [true, false]) {
    const { unmount } = renderInShell(<InSimpleWords invests={onlyInvests ? invests : null} objective={onlyInvests ? null : objective} />);
    expect(screen.getByText(onlyInvests ? invests : fill(copy.objectiveLine, { objective }))).toBeInTheDocument();
    expect(screen.queryByText(onlyInvests ? fill(copy.objectiveLine, { objective }) : invests)).not.toBeInTheDocument();
    expect(screen.getByText(copy.sourceLine)).toBeInTheDocument(); unmount();
  }
});
it("renders nothing when both sources are missing", () => {
  const { container } = renderInShell(<InSimpleWords invests={null} objective={null} />); expect(container).toBeEmptyDOMElement();
});
it("adds no advice words to the factual sentences", () => {
  renderInShell(<InSimpleWords invests={invests} objective={objective} />);
  // The mandatory source disclaimer itself says "who should invest".
  expect(screen.getByTestId("ex-ov-simple").textContent!.replace(copy.sourceLine, "")).not.toMatch(/\b(should|suitable|recommend\w*|best)\b/i);
});
it("shows no score or rank and never relies on tone alone", () => {
  const { container } = renderInShell(<InSimpleWords invests={invests} objective={objective} />);
  expect(screen.getByTestId("ex-ov-simple").textContent).not.toMatch(/\b(rank|score)\b/i); expect(container.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const item of container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
