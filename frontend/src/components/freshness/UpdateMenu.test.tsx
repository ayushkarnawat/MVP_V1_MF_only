import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { fxFlagOff, fxMfcPausedAndDown, fxPriyaOutdated } from "@/lib/freshness/fixtures";
import { FR } from "@/lib/freshness/freshnessCopy";
import { UpdateMenu } from "./UpdateMenu";

function mount(row = fxPriyaOutdated.rows[1]) {
  const handlers = { onUpload: vi.fn(), onFetch: vi.fn(), onClose: vi.fn() };
  render(<UpdateMenu row={row} {...handlers} />);
  return handlers;
}
describe("UpdateMenu", () => {
  it("puts_the_last_used_cas_route_first_and_highlights_it", () => {
    const { onUpload } = mount();
    expect(screen.getByText("Update Priya's data", { exact: true })).toBeInTheDocument();
    const upload = screen.getByTestId("mf-fr-menu-upload");
    const fetch = screen.getByTestId("mf-fr-menu-mfc");
    expect(upload.compareDocumentPosition(fetch) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(upload).toHaveAttribute("data-preferred", "true");
    expect(within(upload).getByText("Upload a new CAS", { exact: true })).toBeInTheDocument();
    expect(within(upload).getByText("How Priya updated last time (24 Oct)", { exact: true })).toBeInTheDocument();
    expect(fetch).toHaveTextContent("Fetch from MF Central");
    fireEvent.click(upload);
    expect(onUpload).toHaveBeenCalledWith("priya");
  });
  it("puts_mf_central_first_when_it_was_used_last", () => {
    const { onFetch } = mount(fxPriyaOutdated.rows[0]);
    const fetch = screen.getByTestId("mf-fr-menu-mfc");
    const upload = screen.getByTestId("mf-fr-menu-upload");
    expect(fetch.compareDocumentPosition(upload) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(fetch).toHaveAttribute("data-preferred", "true");
    fireEvent.click(fetch);
    expect(onFetch).toHaveBeenCalledWith("rahul");
  });
  it("upload_only_skips_the_menu_and_calls_upload", async () => {
    const { onUpload } = mount(fxFlagOff.rows[1]);
    await waitFor(() => expect(onUpload).toHaveBeenCalledWith("priya"));
    expect(screen.queryByTestId("mf-fr-menu")).not.toBeInTheDocument();
  });
  it("wait_note_shows_the_date_and_no_fetch_row", () => {
    mount(fxMfcPausedAndDown.rows[1]);
    expect(screen.getByText(FR.waitLine("3 Dec"), { exact: true })).toBeInTheDocument();
    expect(screen.queryByTestId("mf-fr-menu-mfc")).not.toBeInTheDocument();
  });
  it("escape_closes", () => {
    const { onClose } = mount();
    fireEvent.keyDown(screen.getByTestId("mf-fr-menu"), { key: "Escape" });
    expect(onClose).toHaveBeenCalledOnce();
  });
});
