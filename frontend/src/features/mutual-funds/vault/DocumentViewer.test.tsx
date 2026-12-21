import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { DocumentViewer } from "./DocumentViewer";
import { vaultViewerFixture } from "../fixtures/vaultFixtures";
import { vaultCardCCopy } from "./vaultCopy";
import { expectInteractivity } from "../testing";

afterEach(() => vi.unstubAllGlobals());
it.each(["application/pdf", "image/png"] as const)("05/04: displays %s through a temporary object URL and revokes it on close", async mime => {
  const createObjectURL = vi.fn().mockReturnValue("blob:vault-preview"), revokeObjectURL = vi.fn();
  vi.stubGlobal("URL", Object.assign(class extends URL {}, { createObjectURL, revokeObjectURL }));
  const blob = new Blob(["synthetic"], { type: mime });
  const props = { data: { ...vaultViewerFixture, mime }, open: true, getFile: vi.fn().mockResolvedValue(blob), onDownload: vi.fn(), onMove: vi.fn(), onDelete: vi.fn(), onClose: vi.fn() };
  const { container, rerender } = render(<DocumentViewer {...props} />);
  expect(screen.getByTestId("mf-vault-viewer")).toHaveAttribute("role", "dialog");
  expect(vaultCardCCopy.viewerCaption).toBe("{member} · {registrar} · {period} · came to your forwarding address on {date}");
  expect(screen.getByText("Rahul · CAMS · 1 Oct – 31 Oct 2026 · came to your forwarding address on 02 Nov 2026")).toBeInTheDocument();
  expect(screen.queryByText(/email sync|connected email/i)).not.toBeInTheDocument();
  await vi.waitFor(() => expect(createObjectURL).toHaveBeenCalledWith(blob));
  expect(props.getFile).toHaveBeenCalledWith("doc-1");
  const frame = screen.getByTestId("mf-vault-viewer-frame");
  const media = frame.matches("object, img") ? frame : frame.querySelector("object, img");
  expect(media?.tagName).toBe(mime === "application/pdf" ? "OBJECT" : "IMG");
  expect(media?.getAttribute(mime === "application/pdf" ? "data" : "src")).toBe("blob:vault-preview");
  for (const [id, callback] of [["download", props.onDownload], ["move", props.onMove], ["delete", props.onDelete]] as const) {
    fireEvent.click(screen.getByTestId(`mf-vault-${id}`));
    expect(callback).toHaveBeenCalledWith("doc-1");
  }
  expectInteractivity(container);
  rerender(<DocumentViewer {...props} open={false} />);
  await vi.waitFor(() => expect(revokeObjectURL).toHaveBeenCalledWith("blob:vault-preview"));
});
it("revokes the preview URL on unmount", async () => {
  const revokeObjectURL = vi.fn();
  vi.stubGlobal("URL", Object.assign(class extends URL {}, { createObjectURL: vi.fn().mockReturnValue("blob:vault-unmount"), revokeObjectURL }));
  const { unmount } = render(<DocumentViewer data={vaultViewerFixture} open getFile={vi.fn().mockResolvedValue(new Blob())} onDownload={vi.fn()} onMove={vi.fn()} onDelete={vi.fn()} onClose={vi.fn()} />);
  await vi.waitFor(() => expect(screen.getByTestId("mf-vault-viewer-frame").outerHTML).toContain("blob:vault-unmount"));
  unmount();
  expect(revokeObjectURL).toHaveBeenCalledWith("blob:vault-unmount");
});

it("does not claim uploads were forwarded or invent unavailable page counts", async () => {
  vi.stubGlobal("URL", Object.assign(class extends URL {}, { createObjectURL: vi.fn().mockReturnValue("blob:upload"), revokeObjectURL: vi.fn() }));
  render(<DocumentViewer data={{ ...vaultViewerFixture, document: { ...vaultViewerFixture.document, how_it_came: "Upload" }, pages: 0, page: 0 }} open getFile={vi.fn().mockResolvedValue(new Blob())} onDownload={vi.fn()} onMove={vi.fn()} onDelete={vi.fn()} onClose={vi.fn()} />);
  expect(screen.queryByText(/came to your forwarding address/)).toBeNull();
  expect(screen.queryByText(/Page 0 of 0/)).toBeNull();
});
