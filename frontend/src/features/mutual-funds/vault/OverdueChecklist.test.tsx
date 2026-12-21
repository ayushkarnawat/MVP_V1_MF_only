import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { OverdueChecklist } from "./OverdueChecklist";
import { vaultOverdueFixture } from "../fixtures/vaultFixtures";
import { vaultCardCCopy } from "./vaultCopy";
import { expectInteractivity } from "../testing";

it("VX/09: explains registrar delays and uses forwarding instead of mailbox connection", () => {
  const onCancel = vi.fn(), onUpload = vi.fn(), onRequestAgain = vi.fn();
  const { container } = render(<OverdueChecklist data={vaultOverdueFixture} onCancel={onCancel} onUpload={onUpload} onRequestAgain={onRequestAgain} />);
  expect(screen.getByText("Not arrived yet from KFintech")).toBeInTheDocument();
  expect(screen.getByText("Requested 26 hours ago for Beacon Large Cap ••••8841 and Zeta Liquid ••••4471.")).toBeInTheDocument();
  for (const text of [vaultCardCCopy.checkTitle, vaultCardCCopy.spam, vaultCardCCopy.whoseEmail, vaultCardCCopy.typed, vaultCardCCopy.timing, vaultCardCCopy.forwardFromMember, vaultCardCCopy.closes]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.queryByText(/Connect Asha's email|connected email|email sync/i)).not.toBeInTheDocument();
  for (const [name, callback] of [["Cancel request", onCancel], ["I have it: upload", onUpload], ["Request again ↗", onRequestAgain]] as const) {
    fireEvent.click(screen.getByRole("button", { name }));
    expect(callback).toHaveBeenCalledOnce();
  }
  expectInteractivity(container);
});
