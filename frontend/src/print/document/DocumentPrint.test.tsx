import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { API_BASE_URL, invalidateApiCache } from "../../lib/apiClient";
import { setTokenOverride } from "../../features/auth/session";
import { DocumentPrint } from "./DocumentPrint";

// Test-only wire fixture; money and units stay decimal strings.
const familyTaxDoc = {
  kind: "tax",
  title: "Capital Gains & Tax Report",
  file_name: "Capital-Gains-Tax_Sharma-family_FY2026-27.pdf",
  subtitle: "FY 2026-27",
  chips: ["3 members", "Rules v2026.1"],
  rule_version: "v2026.1",
  parts: [
    {
      heading: "Rahul",
      blocks: [
        { type: "kv", items: [{ key: "Estimated tax", value: "16780.40" }] },
        {
          type: "table", columns: ["Fund", "Units", "Cost", "Sale value", "Gain"], numeric: [1, 2, 3, 4],
          rows: [["Beacon Large Cap", "1210.400", "100000.00", "226500.00", "126500.00"]],
        },
      ],
    },
    { heading: "Priya", blocks: [{ type: "text", text: "Unrealised gains" }] },
    { heading: "Asha", blocks: [{ type: "note", text: "1 lot with unknown date, listed separately" }] },
    {
      heading: "Rule table and disclaimer",
      blocks: [
        { type: "text", text: "Rules v2026.1" },
        { type: "note", text: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks." },
      ],
    },
  ],
};

const jobId = "00000000-0000-4000-8000-000000000012";
const endpoint = `${API_BASE_URL}/reports/jobs/${jobId}/document`;
const fetchSpy = vi.fn<typeof fetch>();
const originalFonts = Object.getOwnPropertyDescriptor(document, "fonts");

beforeEach(() => {
  invalidateApiCache();
  fetchSpy.mockReset();
  fetchSpy.mockResolvedValue(new Response(JSON.stringify(familyTaxDoc), { status: 200, headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", fetchSpy);
  Object.defineProperty(document, "fonts", { configurable: true, value: { ready: Promise.resolve() } });
  vi.spyOn(HTMLImageElement.prototype, "complete", "get").mockReturnValue(true);
  setTokenOverride(null);
  localStorage.setItem("unifolio_session_token", "synthetic-session-token");
  history.replaceState(null, "", `/print/document#pass=synthetic-document-pass&job=${jobId}`);
  delete document.documentElement.dataset.printReady;
  delete document.documentElement.dataset.printError;
});

afterEach(() => {
  cleanup();
  invalidateApiCache();
  setTokenOverride(null);
  localStorage.removeItem("unifolio_session_token");
  if (originalFonts) Object.defineProperty(document, "fonts", originalFonts);
  else Reflect.deleteProperty(document, "fonts");
  delete document.documentElement.dataset.printReady;
  delete document.documentElement.dataset.printError;
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  history.replaceState(null, "", "/");
});

it("prints the cover and familyTaxDoc parts in order, with rules last and all block kinds preserved", async () => {
  render(<DocumentPrint />);
  expect(await screen.findByRole("heading", { name: "Capital Gains & Tax Report" })).toBeInTheDocument();
  expect(screen.getByText("FY 2026-27")).toBeInTheDocument();
  const partNames = ["Rahul", "Priya", "Asha", "Rule table and disclaimer"];
  const headings = screen.getAllByRole("heading").filter(node => partNames.includes(node.textContent ?? ""));
  expect(headings.map(node => node.textContent)).toEqual(partNames);
  expect(screen.getByText("Estimated tax")).toBeInTheDocument();
  expect(screen.getByText("16780.40")).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "Beacon Large Cap" })).toBeInTheDocument();
  expect(screen.getByText("Unrealised gains")).toBeInTheDocument();
  expect(screen.getByText("1 lot with unknown date, listed separately")).toBeInTheDocument();
  expect(screen.getAllByText("Rules v2026.1").length).toBeGreaterThan(0);
  expect(screen.getAllByText("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.").length).toBeGreaterThan(0);
});

it("right-aligns numeric table headers and cells while keeping the fund column nonnumeric", async () => {
  render(<DocumentPrint />);
  const fundCell = await screen.findByRole("cell", { name: "Beacon Large Cap" });
  const table = fundCell.closest("table")!;
  const headers = within(table).getAllByRole("columnheader");
  const cells = within(table).getAllByRole("cell");
  expect(headers.map(node => node.textContent)).toEqual(["Fund", "Units", "Cost", "Sale value", "Gain"]);
  expect(cells.map(node => node.textContent)).toEqual(["Beacon Large Cap", "1210.400", "100000.00", "226500.00", "126500.00"]);
  for (const index of [1, 2, 3, 4]) {
    expect(getComputedStyle(headers[index]).textAlign).toBe("right");
    expect(getComputedStyle(cells[index]).textAlign).toBe("right");
  }
  expect(getComputedStyle(fundCell).textAlign).not.toBe("right");
});

it("sets print-ready only after the document is rendered and fonts are ready", async () => {
  let finishFonts!: () => void;
  const fontsReady = new Promise<void>(resolve => { finishFonts = resolve; });
  Object.defineProperty(document, "fonts", { configurable: true, value: { ready: fontsReady } });
  let finishDocument!: (response: Response) => void;
  fetchSpy.mockImplementationOnce(() => new Promise<Response>(resolve => { finishDocument = resolve; }));
  render(<DocumentPrint />);
  await waitFor(() => expect(fetchSpy).toHaveBeenCalled());
  expect(document.documentElement).not.toHaveAttribute("data-print-ready");
  await act(async () => {
    finishDocument(new Response(JSON.stringify(familyTaxDoc), { status: 200, headers: { "Content-Type": "application/json" } }));
  });
  await screen.findByRole("heading", { name: "Asha" });
  expect(document.documentElement).not.toHaveAttribute("data-print-ready");
  await act(async () => { finishFonts(); await fontsReady; });
  await waitFor(() => expect(document.documentElement).toHaveAttribute("data-print-ready", "true"));
});

it("fetches only the document route with the print pass, without dashboard or session-token reads", async () => {
  render(<DocumentPrint />);
  await waitFor(() => expect(document.documentElement).toHaveAttribute("data-print-ready", "true"));
  expect(screen.getByRole("heading", { name: "Rahul" })).toBeInTheDocument();
  expect(fetchSpy).toHaveBeenCalledTimes(1);
  const [input, init] = fetchSpy.mock.calls[0];
  const request = new Request(input, init);
  expect(request.url).toBe(endpoint);
  expect(request.method).toBe("GET");
  expect(request.headers.get("Authorization")).toBe("Bearer synthetic-document-pass");
  expect(request.url).not.toContain("synthetic-document-pass");
});
