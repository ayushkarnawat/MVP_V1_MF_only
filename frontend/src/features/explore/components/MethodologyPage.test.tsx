import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreMethodologyCopy as copy } from "../exploreCopy";
import { methodologySchema } from "../types";
import type { ScoreMethodology } from "../types";
import { MethodologyPage } from "./MethodologyPage";

function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function fixture() {
  const value: ScoreMethodology = {
    status: "ready", methodology_version: "2.0", sections: [
      { key: "inputs", title: "Inputs", paragraphs: ["Seven stored inputs make up the score.", "The weights total 100%."] },
      { key: "peer_groups", title: "Peer groups", paragraphs: ["Funds are compared within the same category and plan.", "<em>Stored text stays text.</em>"] },
    ],
  };
  return checked(methodologySchema, value) as ScoreMethodology;
}
beforeEach(() => { vi.spyOn(api, "getScoreMethodology").mockResolvedValue(fixture()); });
afterEach(() => vi.restoreAllMocks());
async function ready() {
  const view = renderInShell(<MethodologyPage />);
  await screen.findAllByTestId("ex-score-method-section");
  return view;
}

it("requests the method and renders its heading, version and exact section paragraphs in API order", async () => {
  await ready();
  expect(vi.mocked(api.getScoreMethodology).mock.calls[0]).toEqual([expect.any(AbortSignal)]);
  const page = screen.getByTestId("ex-score-method");
  const headings = within(page).getAllByRole("heading", { level: 1 });
  expect(headings).toHaveLength(1);
  expect(headings[0].textContent).toBe(copy.methodTitle);
  expect(screen.getByTestId("ex-score-method-version").textContent).toBe(fill(copy.methodVersion, { version: "2.0" }));
  const sections = within(page).getAllByTestId("ex-score-method-section");
  expect(sections).toHaveLength(2);
  for (const [index, section] of fixture().sections.entries()) {
    expect(sections[index]).toHaveAttribute("data-key", section.key);
    expect(within(sections[index]).getByRole("heading", { name: (n: string) => n === section.title })).toBeInTheDocument();
    expect(Array.from(sections[index].querySelectorAll("p"), p => p.textContent)).toEqual(section.paragraphs);
  }
  expect(page.querySelector("em")).toBeNull();
});

it("explains a missing methodology with its own sentence", async () => {
  vi.mocked(api.getScoreMethodology).mockResolvedValue(checked(methodologySchema, { status: "unavailable", reason: "methodology_missing" }));
  renderInShell(<MethodologyPage />);
  expect((await screen.findByTestId("ex-score-method-unavailable")).textContent).toBe(copy.methodMissing);
  expect(screen.queryByTestId("ex-score-method-section")).toBeNull();
});

it("reveals nothing about the methodology while the score switch is off", async () => {
  vi.mocked(api.getScoreMethodology).mockResolvedValue(checked(methodologySchema, { status: "unavailable", reason: "score_off" }));
  renderInShell(<MethodologyPage />);
  expect(await screen.findByText("We could not find this page.")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-score-method")).toBeNull();
  expect(screen.queryByText(copy.methodTitle)).toBeNull();
  expect(screen.queryByText(copy.methodMissing)).toBeNull();
  expect(screen.queryByTestId("ex-score-method-section")).toBeNull();
});

it("renders nothing while loading, so no title flashes before the not-found page, and preserves a sibling", () => {
  vi.mocked(api.getScoreMethodology).mockReturnValue(new Promise(() => {}));
  renderInShell(<><MethodologyPage /><p data-testid="sibling" /></>);
  expect(screen.queryByTestId("ex-score-method")).toBeNull();
  expect(screen.queryByText(copy.methodTitle)).toBeNull();
  expect(screen.queryByTestId("ex-score-method-section")).toBeNull();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("shows the page failure state and retries without removing a sibling", async () => {
  vi.mocked(api.getScoreMethodology).mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<><MethodologyPage /><p data-testid="sibling" /></>);
  const error = await screen.findByTestId("ex-score-method-error");
  expect(error.matches('[role="alert"]') ? error : within(error).getByRole("alert")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-score-method-section")).toBeNull();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
  const before = vi.mocked(api.getScoreMethodology).mock.calls.length;
  vi.mocked(api.getScoreMethodology).mockResolvedValue(fixture());
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findAllByTestId("ex-score-method-section");
  expect(api.getScoreMethodology).toHaveBeenCalledTimes(before + 1);
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("orders the one page heading, version and sections without embedding a score card", async () => {
  await ready();
  const page = screen.getByTestId("ex-score-method");
  const h1 = within(page).getByRole("heading", { level: 1, name: (n: string) => n === copy.methodTitle });
  const version = within(page).getByTestId("ex-score-method-version");
  const sections = within(page).getAllByTestId("ex-score-method-section");
  const nodes = [h1, version, ...sections];
  for (let index = 0; index < nodes.length - 1; index++) expect(nodes[index].compareDocumentPosition(nodes[index + 1]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
  expect(screen.queryByTestId("ex-score-card")).toBeNull();
});

it("methodology_mentions_full_precision_ranking", async () => {
  await ready();
  const tie = screen.getByTestId("qf-sc-methodology-tie");
  expect(tie).toHaveTextContent(copy.tieLine);
  expect(tie.textContent).toMatch(/full-precision/i);
});
