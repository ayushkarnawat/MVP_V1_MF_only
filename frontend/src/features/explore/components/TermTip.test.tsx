import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { exploreTermTipCopy as copy, exploreRiskCopy } from "../exploreCopy";
import { exploreTerms, type TermKey } from "../exploreTerms";
import { TermTip } from "./TermTip";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));

it("K1 opens the exact definition and Escape returns focus to its button", async () => {
  const label = exploreRiskCopy.metricLabels.sortino;
  renderInShell(<TermTip term="sortino" label={label} />);
  expect(screen.getByTestId("ex-risk-term")).toHaveAttribute("data-term", "sortino");
  const button = screen.getByRole("button", { name: (n: string) => n === fill(copy.open, { label }) });
  expect(button).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  act(() => button.focus());
  fireEvent.click(button);
  const dialog = await screen.findByRole("dialog");
  expect(within(dialog).getAllByText(exploreTerms.sortino)).toHaveLength(1);
  expect(button).toHaveAttribute("aria-expanded", "true");
  fireEvent.keyDown(document, { key: "Escape" });
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  expect(button).toHaveFocus();
});

it("K2 explains every approved term exactly once", async () => {
  for (const term of Object.keys(exploreTerms) as TermKey[]) {
    const view = renderInShell(<TermTip term={term} label={term} />);
    fireEvent.click(screen.getByRole("button", { name: (n: string) => n === fill(copy.open, { label: term }) }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getAllByText(exploreTerms[term])).toHaveLength(1);
    view.unmount();
  }
});
