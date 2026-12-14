import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { exploreCopy as copy } from "../exploreCopy";
import { formatPercent } from "@/lib/format";
import { formatDate } from "../exploreFormat";
import type { FitResult, FitUnavailable } from "../types";
import ready from "../fixtures/portfolio_fit.json";
import consentRequired from "../fixtures/portfolio_fit_consent_required.json";
import noPortfolio from "../fixtures/portfolio_fit_no_portfolio.json";
import noLookthrough from "../fixtures/portfolio_fit_no_lookthrough.json";
import noDisclosure from "../fixtures/portfolio_fit_no_disclosure.json";
import partial from "../fixtures/portfolio_fit_partial.json";
import { PortfolioFitCard } from "./PortfolioFitCard";

const id = "00000000-0000-0000-0000-000000000091";
const onAddStatement = vi.fn();
let result: FitResult | FitUnavailable;
let accepted: boolean;
let fail: boolean;
const fetcher = vi.fn<typeof fetch>();
const fitCalls = () => fetcher.mock.calls.filter(([url]) => String(url).includes(`/funds/${id}/portfolio-fit`));
beforeEach(() => {
  invalidateApiCache();
  result = ready as FitResult; accepted = true; fail = false;
  onAddStatement.mockClear(); fetcher.mockReset();
  fetcher.mockImplementation(async (url, init) => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path === "/explore/portfolio-fit/consent") {
      if (init?.method === "POST") { accepted = true; return new Response(null, { status: 204 }); }
      return Response.json({ document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted });
    }
    if (path === `/explore/funds/${id}/portfolio-fit`) {
      if (fail) throw new TypeError("fixture network failure");
      return Response.json(result);
    }
    throw new Error(`Unexpected request: ${path}`);
  });
  vi.stubGlobal("fetch", fetcher);
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() { render(<PortfolioFitCard schemeId={id} scope="combined" onAddStatement={onAddStatement} />); }

it("shows the overlap result with shared stocks, their source funds, dates and caveats", async () => {
  mount();
  expect(await screen.findByTestId("ex-fit-ring")).toHaveTextContent(/54\.8/);
  const card = screen.getByTestId("ex-fit-card");
  expect(card).toHaveTextContent(formatDate(ready.as_of));
  const rows = within(screen.getByTestId("ex-fit-table")).getAllByTestId("ex-fit-row");
  expect(rows).toHaveLength(ready.shared_stocks.length);
  for (const [i, stock] of ready.shared_stocks.entries()) {
    expect(rows[i]).toHaveTextContent(stock.name);
    expect(rows[i]).toHaveTextContent(formatPercent(stock.weight_in_fund));
    expect(rows[i]).toHaveTextContent(formatPercent(stock.weight_in_portfolio));
    expect(rows[i]).toHaveTextContent(copy.fitMessages.heldVia.replace("{count}", String(stock.held_via.length)));
  }
  expect(screen.getAllByTestId("ex-fit-caveat").map(node => node.textContent).join(" ")).toContain(copy.disclosureCaveat);
  expect(card).toHaveTextContent(copy.overlapCaveat);
  // The approved explanatory caveat itself says "not good or bad".
  const descriptive = card.cloneNode(true) as HTMLElement;
  descriptive.querySelectorAll('[data-testid="ex-fit-caveat"]').forEach(node => node.remove());
  expect(descriptive.textContent).not.toMatch(/\b(good|bad)\b/i);
});
it("asks for consent before requesting portfolio data and reloads in place after Show me", async () => {
  result = consentRequired as FitUnavailable; accepted = false;
  mount();
  const step = await screen.findByTestId("ex-fit-consent");
  expect(step).toHaveTextContent(copy.consentTitle);
  expect(step).toHaveTextContent(copy.consentDescription);
  expect(fitCalls()).toHaveLength(0);
  result = ready as FitResult;
  fireEvent.click(screen.getByTestId("ex-fit-consent-give"));
  expect(await screen.findByTestId("ex-fit-ring")).toBeInTheDocument();
  const post = fetcher.mock.calls.find(([, init]) => init?.method === "POST");
  expect(post?.[1]?.body).toBe(JSON.stringify({ action: "give" }));
  expect(String(post?.[0])).toContain("/explore/portfolio-fit/consent");
  expect(fitCalls()).toHaveLength(1);
  await waitFor(() => expect(screen.getByRole("heading", { name: copy.fitTitle })).toHaveFocus());
});
it("keeps the card locked when consent is declined", async () => {
  result = consentRequired as FitUnavailable; accepted = false;
  mount();
  fireEvent.click(await screen.findByTestId("ex-fit-consent-later"));
  expect(await screen.findByTestId("ex-fit-locked")).toHaveTextContent(copy.fitLockedTitle);
  expect(fitCalls()).toHaveLength(0);
  expect(fetcher.mock.calls.some(([, init]) => init?.method === "POST")).toBe(false);
});
it("shows the bold unlock prompt with a working statement action when there is no portfolio", async () => {
  result = noPortfolio as FitUnavailable;
  mount();
  const locked = await screen.findByTestId("ex-fit-locked");
  expect(locked).toHaveTextContent(copy.fitLockedTitle);
  expect(locked).toHaveTextContent(copy.fitLockedDescription);
  expect(screen.getByTestId("ex-state-unlock")).toHaveTextContent(copy.states.unlock);
  expect(locked.querySelector('[aria-hidden="true"]')).not.toBeNull();
  fireEvent.click(within(locked).getByRole("button", { name: copy.addStatement }));
  expect(onAddStatement).toHaveBeenCalledOnce();
  expect(screen.queryByTestId("ex-fit-ring")).not.toBeInTheDocument();
});
it("explains that a newly imported portfolio is still being analysed", async () => {
  result = noLookthrough as FitUnavailable; mount();
  expect(await screen.findByText(copy.fitMessages.stillAnalysing)).toBeInTheDocument();
  expect(screen.queryByTestId("ex-fit-ring")).not.toBeInTheDocument();
});
it("explains that the fund house has no readable disclosure", async () => {
  result = noDisclosure as FitUnavailable; mount();
  expect(await screen.findByText(copy.fitMessages.noDisclosure)).toBeInTheDocument();
  expect(screen.queryByTestId("ex-fit-ring")).not.toBeInTheDocument();
});
it("shows a partial result as a floor with the counted and total portfolio stocks", async () => {
  result = partial as FitResult; mount();
  await screen.findByTestId("ex-fit-ring");
  expect(screen.getByTestId("ex-fit-card")).toHaveTextContent(copy.fitMessages.truncated.replace("{counted}", "100").replace("{total}", "130"));
});
it("keeps a failed request local and retries the result", async () => {
  fail = true; mount();
  const alert = await screen.findByRole("alert");
  fail = false;
  fireEvent.click(within(alert).getByRole("button"));
  expect(await screen.findByTestId("ex-fit-ring")).toBeInTheDocument();
});
