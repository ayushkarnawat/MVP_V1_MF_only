import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { RequestPlanDrawer } from "./RequestPlanDrawer";
import { vaultPlanFixtures, vaultWrittenInstructionsFixtures } from "../fixtures/vaultFixtures";
import { vaultCardBCopy } from "./vaultCopy";
import { expectInteractivity } from "../testing";

it("shows approved written steps for KFintech without a watch-video button", () => {
  render(<RequestPlanDrawer data={vaultPlanFixtures.forwardingOn} copyText={vi.fn()} openRegistrar={vi.fn()} createRequest={vi.fn()} onMakeAutomatic={vi.fn()} />);
  const group = screen.getAllByTestId("mf-vault-plan-group").find(group => within(group).queryByText("KFintech"))!;
  for (const step of vaultWrittenInstructionsFixtures.kfintech.steps) {
    expect(within(group).getByText(step)).toBeInTheDocument();
  }
  expect(within(group).queryByRole("button", { name: /watch|video/i })).toBeNull();
  expect(within(group).queryByRole("link", { name: /watch|video/i })).toBeNull();
});

it("VR/02: copies selected CAMS folios; posts requests before MakeAutomatic", async () => {
  const copyText = vi.fn().mockResolvedValue(undefined), openRegistrar = vi.fn();
  const createRequest = vi.fn().mockResolvedValue(undefined), onMakeAutomatic = vi.fn();
  const { container } = render(<RequestPlanDrawer data={vaultPlanFixtures.forwardingOn} copyText={copyText} openRegistrar={openRegistrar} createRequest={createRequest} onMakeAutomatic={onMakeAutomatic} />);
  const groups = screen.getAllByTestId("mf-vault-plan-group");
  expect(groups).toHaveLength(2);
  fireEvent.click(within(groups[0]).getByTestId("mf-vault-copy-folios"));
  expect(copyText).toHaveBeenCalledWith("2210, 1094");
  fireEvent.click(within(groups[0]).getByTestId("mf-vault-open-registrar"));
  expect(openRegistrar).toHaveBeenCalledWith("cams");
  fireEvent.click(screen.getByTestId("mf-vault-requested"));
  await vi.waitFor(() => expect(onMakeAutomatic).toHaveBeenCalledOnce());
  expect(createRequest.mock.calls.map(call => call[0])).toEqual([
    { member_id: "rahul", registrar: "cams", folio_ids: ["folio-2210", "folio-1094"], period_from: null, period_to: null },
    { member_id: "rahul", registrar: "kfintech", folio_ids: ["folio-8841"], period_from: null, period_to: null },
  ]);
  expect(Math.max(...createRequest.mock.invocationCallOrder)).toBeLessThan(onMakeAutomatic.mock.invocationCallOrder[0]);
  expectInteractivity(container);
});
it.each([true, false])("VS/04, VR/02: forwarding explanation (%s)", forwarding_enabled => {
  render(<RequestPlanDrawer data={{ ...vaultPlanFixtures.forwardingOn, forwarding_enabled }} copyText={vi.fn()} openRegistrar={vi.fn()} createRequest={vi.fn()} onMakeAutomatic={vi.fn()} />);
  expect(screen.getByText(forwarding_enabled ? vaultCardBCopy.forwardingOn : vaultCardBCopy.forwardingOff)).toBeInTheDocument();
  expect(screen.queryByText(/Your email is connected/)).not.toBeInTheDocument();
});
it("a failed request shows approved error and does not open MakeAutomatic", async () => {
  const onMakeAutomatic = vi.fn();
  render(<RequestPlanDrawer data={vaultPlanFixtures.forwardingOn} copyText={vi.fn()} openRegistrar={vi.fn()} createRequest={vi.fn().mockRejectedValue(new Error("synthetic failure"))} onMakeAutomatic={onMakeAutomatic} />);
  fireEvent.click(screen.getByTestId("mf-vault-requested"));
  expect(await screen.findByText(vaultCardBCopy.errors.request_failed)).toBeInTheDocument();
  expect(onMakeAutomatic).not.toHaveBeenCalled();
});
