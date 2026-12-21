import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import * as api from "./api";
import { FixDrawer } from "./FixDrawer";
import { fxNeedsAttention, fxMissing, fxKycCompare } from "./fixtures";
import { fixSteps } from "./steps";
import { folioHealthCopy as copy } from "./folioHealthCopy";
vi.mock("./api", () => ({ markSubmitted: vi.fn(), dismissMissing: vi.fn() }));
beforeEach(() => { vi.resetAllMocks(); vi.mocked(api.markSubmitted).mockResolvedValue(undefined); vi.mocked(api.dismissMissing).mockResolvedValue(undefined); });
const context = { memberName: "Asha Sharma", fundName: "Crest Mid Cap", registrar: "KFintech" as const, mfcLive: false };
it.each([false, true])("nominee drawer orders FH steps and gates the MF Central link: %s", async mfcLive => {
  const row = fxNeedsAttention.rows[1];
  render(<FixDrawer row={row} context={{ ...context, mfcLive }} onClose={vi.fn()} />);
  const drawer = screen.getByTestId("mf-fh-drawer");
  expect(drawer).toHaveAttribute("role", "dialog");
  expect(drawer).toHaveAttribute("aria-modal", "true");
  expect(screen.getByRole("heading", { name: "Add a nominee" })).toBeInTheDocument();
  expect(screen.getByText("Crest Mid Cap · folio ••••8820 · Asha Sharma")).toBeInTheDocument();
  expect(screen.getByText(fixSteps(row.check, context).intro!)).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-fh-drawer-step").map(step => step.textContent?.replace(/^\d\s*/, ""))).toEqual(fixSteps(row.check, context).steps);
  expect(screen.getByTestId("mf-fh-registrar-link")).toHaveTextContent("Open KFintech investor service");
  expect(screen.queryByTestId("mf-fh-mfc-link") !== null).toBe(mfcLive);
  if (mfcLive) expect(screen.getByTestId("mf-fh-mfc-link")).toHaveTextContent("Do it on MF Central");
  expect(screen.queryByText("Shown only when MF Central is live")).not.toBeInTheDocument();
  expect(screen.getByText(copy.fixFooter)).toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-fh-submit"));
  await waitFor(() => expect(api.markSubmitted).toHaveBeenCalledWith(row.folio_id, "nominee_missing"));
  const toast = await screen.findByTestId("mf-fh-toast");
  expect(toast).toHaveAttribute("role", "status");
  expect(toast).toHaveTextContent("Marked as submitted. We'll confirm when Asha's next statement arrives.");
});
it("CAMS is named and an absent registrar gets no fabricated link", () => {
  const view = render(<FixDrawer row={fxNeedsAttention.rows[2]} context={{ ...context, registrar: "CAMS" }} onClose={vi.fn()} />);
  expect(screen.getByTestId("mf-fh-registrar-link")).toHaveTextContent("Open CAMS investor service");
  view.rerender(<FixDrawer row={fxNeedsAttention.rows[2]} context={{ ...context, registrar: null }} onClose={vi.fn()} />);
  expect(screen.queryByTestId("mf-fh-registrar-link")).not.toBeInTheDocument();
});
it("missing-folio dialog shows last known facts; It was sold dismisses only that folio", async () => {
  const row = fxMissing.rows[0];
  render(<FixDrawer row={row} context={{ ...context, fundName: "Beacon Liquid", registrar: "CAMS" }} onClose={vi.fn()} />);
  expect(screen.getByText("Folio missing from the latest statement")).toBeInTheDocument();
  expect(screen.getByText("Last seen")).toBeInTheDocument();
  expect(screen.getByText("CAS to 30 Sep 2026 · 1,204.551 units")).toBeInTheDocument();
  expect(screen.getByText("Not in")).toBeInTheDocument();
  expect(screen.getByText("CAS to 31 Oct 2026")).toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-fh-sold"));
  await waitFor(() => expect(api.dismissMissing).toHaveBeenCalledWith(row.folio_id));
  expect(api.markSubmitted).not.toHaveBeenCalled();
});
it("KYC shows both source cards, warning and address proof steps", () => {
  render(<FixDrawer row={fxKycCompare.rows[0]} context={{ ...context, memberName: "Rahul Sharma", fundName: "Evergreen ELSS" }} onClose={vi.fn()} />);
  for (const text of ["From your CAS (31 Oct)", "KYC: OK", "A CAS shows only OK / NOT OK", "From MF Central (28 Nov) · used", "On hold · address proof", "Newer and more detailed", copy.kycWarning, copy.kycUpdate]) expect(screen.getByText(text)).toBeInTheDocument();
});
it("Escape and X close", () => {
  const onClose = vi.fn();
  render(<FixDrawer row={fxNeedsAttention.rows[1]} context={context} onClose={onClose} />);
  fireEvent.keyDown(screen.getByTestId("mf-fh-drawer"), { key: "Escape" });
  fireEvent.click(screen.getByTestId("mf-fh-drawer-close"));
  expect(onClose).toHaveBeenCalledTimes(2);
});
it("saving prevents duplicate submits; failure leaves a recoverable error", async () => {
  let fail: (error: Error) => void = () => {};
  vi.mocked(api.markSubmitted).mockReturnValue(new Promise((_resolve, reject) => { fail = reject; }));
  render(<FixDrawer row={fxNeedsAttention.rows[1]} context={context} onClose={vi.fn()} />);
  fireEvent.click(screen.getByTestId("mf-fh-submit"));
  expect(screen.getByTestId("mf-fh-submit")).toBeDisabled();
  fail(new Error("offline"));
  expect(await screen.findByText(copy.saveError)).toBeInTheDocument();
  expect(screen.getByTestId("mf-fh-submit")).toBeEnabled();
});


import { openNote } from "@/lib/journal/noteIntent";
vi.mock("@/lib/journal/noteIntent", async importOriginal => ({ ...await importOriginal<typeof import("@/lib/journal/noteIntent")>(), openNote: vi.fn() }));

it("Journal wiring: Note what I did links the exact folio and member", () => {
  const row = fxNeedsAttention.rows[1];
  render(<FixDrawer row={row} context={context} onClose={vi.fn()} />);
  const button = screen.getByTestId("mf-02-note-this");
  expect(button).toHaveAccessibleName("Note what I did");
  fireEvent.click(button);
  expect(openNote).toHaveBeenLastCalledWith(expect.objectContaining({ source: "folio_health", links: [{ kind: "folio", targetId: row.folio_id, label: row.folio_masked }, { kind: "member", targetId: row.member_id, label: row.member_name }] }));
});
