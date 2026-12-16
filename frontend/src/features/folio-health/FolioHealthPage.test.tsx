import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./api";
import { FolioHealthPage } from "./FolioHealthPage";
import { folioHealthCopy as copy } from "./folioHealthCopy";
import { fxNeedsAttention, fxContacts, fxAllGood, fxEmptyFamily, fxCasOnly, fxMfcOnly, fxMixed } from "./fixtures";
vi.mock("./api", () => ({ getFolioHealth: vi.fn(), markSubmitted: vi.fn(), dismissMissing: vi.fn() }));
beforeEach(() => { vi.resetAllMocks(); vi.mocked(api.getFolioHealth).mockResolvedValue(structuredClone(fxNeedsAttention)); });
function page(memberId?: string) {
  return render(<TestScopeProvider scope={memberId ? { memberId, viewMode: "member" } : { viewMode: "aggregate", memberId: null }}><FolioHealthPage mfcLive={false} /></TestScopeProvider>);
}
it("header, family scope, segment API, Data as on and the standard line", async () => {
  page();
  await screen.findByTestId("mf-fh-table");
  expect(screen.getByTestId("mf-fh-page")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Folio health" })).toBeInTheDocument();
  expect(screen.queryByText("New", { exact: true })).not.toBeInTheDocument();
  expect(screen.getByText(copy.sub(12))).toBeInTheDocument();
  expect(api.getFolioHealth).toHaveBeenCalledWith({ view: "attention" });
  expect(screen.getByText(/Data as on/)).toBeInTheDocument();
  expect(screen.getByText(copy.standardLine)).toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-fh-seg-all"));
  await waitFor(() => expect(api.getFolioHealth).toHaveBeenLastCalledWith({ view: "all" }));
  fireEvent.click(screen.getByTestId("mf-fh-seg-attention"));
  await waitFor(() => expect(api.getFolioHealth).toHaveBeenLastCalledWith({ view: "attention" }));
  fireEvent.click(screen.getByTestId("mf-fh-what-we-check"));
  expect(screen.getByTestId("mf-fh-check-dialog")).toBeInTheDocument();
});
it("one-member scope follows useScope", async () => {
  page("priya");
  await waitFor(() => expect(api.getFolioHealth).toHaveBeenCalledWith({ memberId: "priya", view: "attention" }));
});
it("contact banner uses neutral wording and explains the CAS request email", async () => {
  vi.mocked(api.getFolioHealth).mockResolvedValue(structuredClone(fxContacts));
  page();
  const banner = await screen.findByTestId("mf-fh-banner");
  expect(banner).toHaveTextContent("Priya's contact details come from the CAS.");
  expect(banner).toHaveTextContent(copy.casContactBody("p••••@gmail.com"));
  expect(banner.textContent).not.toMatch(/\bher\b|\bhis\b/i);
});
it("all good replaces the table; empty and load errors remain distinct", async () => {
  vi.mocked(api.getFolioHealth).mockResolvedValue(structuredClone(fxAllGood));
  const view = page();
  expect(await screen.findByTestId("mf-fh-allgood")).toHaveTextContent("All 12 folios look fine");
  expect(screen.queryByTestId("mf-fh-table")).not.toBeInTheDocument();
  view.unmount();
  vi.mocked(api.getFolioHealth).mockResolvedValue(structuredClone(fxEmptyFamily));
  const empty = page();
  expect(await screen.findByText(copy.empty)).toBeInTheDocument();
  empty.unmount();
  vi.mocked(api.getFolioHealth).mockRejectedValue(new Error("offline"));
  page();
  expect(await screen.findByText(copy.error)).toBeInTheDocument();
});
it("loading is explicit", () => {
  vi.mocked(api.getFolioHealth).mockReturnValue(new Promise(() => {}));
  page();
  expect(screen.getByText(copy.loading)).toBeInTheDocument();
});
it.each([["CAS", fxCasOnly, "CAS · detailed"], ["MF Central", fxMfcOnly, "MF Central"], ["mixed", fxMixed, "CAS · detailed"]] as const)("%s source rows render without exposing gated action links", async (_name, fixture, source) => {
  vi.mocked(api.getFolioHealth).mockResolvedValue(structuredClone(fixture));
  page();
  expect((await screen.findAllByTestId("mf-fh-source"))[0]).toHaveTextContent(source);
  expect(screen.queryByTestId("mf-fh-mfc-link")).not.toBeInTheDocument();
  for (const link of screen.queryAllByRole("link")) expect(link.textContent).not.toContain("MF Central");
});
