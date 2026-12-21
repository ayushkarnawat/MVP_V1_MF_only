import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ForwardingSetupDrawer } from "./ForwardingSetupDrawer";
import { vaultForwardingFixtures } from "../fixtures/vaultFixtures";
import { vaultForwardingCopy, vaultForwardingSetupNote } from "./vaultCopy";
import { expectInteractivity } from "../testing";
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });
const callbacks = () => ({ getInbox: vi.fn().mockResolvedValue(vaultForwardingFixtures.address.inbox), onClose: vi.fn(), onGetStatements: vi.fn(), onWatchTutorial: vi.fn() });
it("VF/01 copies the private address, selects a provider and opens the tutorial", async () => {
  const writeText = vi.fn().mockResolvedValue(undefined); vi.stubGlobal("navigator", { clipboard: { writeText } });
  const props = callbacks(); const { container } = render(<ForwardingSetupDrawer data={vaultForwardingFixtures.address} open {...props} />);
  expect(screen.getByTestId("mf-vault-fwd")).toHaveAttribute("role", "dialog"); expect(screen.getAllByTestId("mf-vault-fwd-step")).toHaveLength(4);
  fireEvent.click(screen.getByTestId("mf-vault-fwd-copy")); expect(writeText).toHaveBeenCalledWith(vaultForwardingFixtures.address.inbox.address);
  const providers = screen.getAllByTestId("mf-vault-fwd-provider"); expect(providers).toHaveLength(3);
  fireEvent.click(screen.getByText("Outlook / Hotmail")); expect(screen.getByText("Outlook / Hotmail")).toHaveAttribute("aria-pressed", "true");
  expect(screen.queryByRole("button", { name: "Watch: set up forwarding in Gmail · 41 sec" })).toBeNull();
  fireEvent.click(screen.getByText("Gmail"));
  fireEvent.click(screen.getByRole("button", { name: "Watch: set up forwarding in Gmail · 41 sec" })); expect(props.onWatchTutorial).toHaveBeenCalledOnce();
  expect(screen.queryByText(/connect your email/i)).toBeNull(); expectInteractivity(container);
});
it("VF/02 polls getInbox every 3 s, shows 482913 and stops on close", async () => {
  vi.useFakeTimers(); const props = callbacks(); props.getInbox.mockResolvedValue(vaultForwardingFixtures.code.inbox);
  const { rerender, unmount } = render(<ForwardingSetupDrawer data={vaultForwardingFixtures.waiting} open {...props} />);
  expect(screen.getByText("Waiting for Gmail's confirmation email…")).toBeInTheDocument();
  const initialCalls = props.getInbox.mock.calls.length;
  await act(() => vi.advanceTimersByTimeAsync(2999)); expect(props.getInbox).toHaveBeenCalledTimes(initialCalls);
  await act(() => vi.advanceTimersByTimeAsync(1)); expect(props.getInbox).toHaveBeenCalledTimes(initialCalls + 1);
  expect(screen.getByTestId("mf-vault-fwd-code")).toHaveTextContent("482913");
  rerender(<ForwardingSetupDrawer data={vaultForwardingFixtures.waiting} open={false} {...props} />);
  await act(() => vi.advanceTimersByTimeAsync(9000)); expect(props.getInbox).toHaveBeenCalledTimes(initialCalls + 1);
  unmount(); await act(() => vi.advanceTimersByTimeAsync(3000)); expect(props.getInbox).toHaveBeenCalledTimes(initialCalls + 1);
});
it("VF/03 copies only the confirmation code", () => {
  const writeText = vi.fn().mockResolvedValue(undefined); vi.stubGlobal("navigator", { clipboard: { writeText } });
  render(<ForwardingSetupDrawer data={vaultForwardingFixtures.code} open {...callbacks()} />);
  fireEvent.click(screen.getByRole("button", { name: "Copy code" })); expect(writeText).toHaveBeenCalledWith("482913");
});
it("VF/04 copies the exact filter and removes the obsolete connected-email option", () => {
  const writeText = vi.fn().mockResolvedValue(undefined); vi.stubGlobal("navigator", { clipboard: { writeText } });
  render(<ForwardingSetupDrawer data={vaultForwardingFixtures.filter} open {...callbacks()} />);
  expect(screen.getByTestId("mf-vault-fwd-filter-text")).toHaveTextContent(vaultForwardingCopy.filter);
  fireEvent.click(screen.getByRole("button", { name: "Copy search text" })); expect(writeText).toHaveBeenCalledWith("from:(camsonline.com OR kfintech.com OR nsdl.co.in OR cdslindia.com) has:attachment");
  expect(screen.getByText(vaultForwardingSetupNote)).toBeInTheDocument(); expect(screen.queryByText(/connect your email instead/i)).toBeNull();
});
it("VF/05 requests a statement or closes after setup", () => {
  const props = callbacks(); render(<ForwardingSetupDrawer data={vaultForwardingFixtures.done} open {...props} />);
  expect(screen.getByText("Forwarding is set up")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Get statements" })); expect(props.onGetStatements).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: /^Close$/ })); expect(props.onClose).toHaveBeenCalledOnce();
});

it("Decision K: Outlook has three steps, exact instructions, no Gmail code or video", async () => {
  vi.useFakeTimers(); const props = callbacks();
  render(<ForwardingSetupDrawer data={vaultForwardingFixtures.address} open {...props} />);
  fireEvent.click(screen.getByText("Outlook / Hotmail"));
  expect(screen.getAllByTestId("mf-vault-fwd-step")).toHaveLength(3);
  expect(screen.getByText("Add the rule")).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-vault-fwd-step").at(-1)).toHaveTextContent("3Done");
  fireEvent.click(screen.getByTestId("mf-vault-fwd-next"));
  expect(screen.getByText("In Outlook on the web, open Settings › Mail › Rules › Add new rule. Under Condition choose From and add camsonline.com, kfintech.com, nsdl.co.in and cdslindia.com. Under Action choose Forward to, enter your vault address, then Save.")).toBeInTheDocument();
  expect(screen.getByText("Work or school accounts may block forwarding. If the rule does not work, forward statements by hand or upload them.")).toBeInTheDocument();
  await act(() => vi.advanceTimersByTimeAsync(9000)); expect(props.getInbox).not.toHaveBeenCalled();
  expect(screen.queryByText(/Waiting for Gmail/)).toBeNull();
  fireEvent.click(screen.getByTestId("mf-vault-fwd-next"));
  expect(screen.getByText("Forwarding is set up")).toBeInTheDocument();
});
it("Decision K: Other offers manual forwarding, without Gmail steps", () => {
  render(<ForwardingSetupDrawer data={vaultForwardingFixtures.address} open {...callbacks()} />);
  fireEvent.click(screen.getByText("Other"));
  expect(screen.getByText("Forward each statement email to your vault address, or upload the PDF.")).toBeInTheDocument();
  expect(screen.queryByText(/Watch: set up forwarding/)).toBeNull();
  expect(screen.queryByText("Confirm in Gmail")).toBeNull();
});
