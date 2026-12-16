import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import type { VaultConsentStatusOut } from "@/features/mutual-funds/vault/vaultApi";
import { deleteVaultDocumentsNow, getVaultConsentStatus, withdrawVaultConsent } from "@/features/mutual-funds/vault/vaultApi";
import { VaultConsentCard } from "./VaultConsentCard";

vi.mock("@/features/mutual-funds/vault/vaultApi", () => ({
  getVaultConsentStatus: vi.fn(),
  withdrawVaultConsent: vi.fn(),
  deleteVaultDocumentsNow: vi.fn(),
}));

const GIVEN: VaultConsentStatusOut = {
  storing: "given", forwarding: "given", withdrawn_at: null, delete_after: null, documents_left: 4, on_hold: false,
};
const WITHDRAWN: VaultConsentStatusOut = {
  storing: "withdrawn", forwarding: "withdrawn", withdrawn_at: "2026-12-16T06:00:00Z",
  delete_after: "2027-01-15T06:00:00Z", documents_left: 4, on_hold: false,
};

beforeEach(() => {
  vi.clearAllMocks();
});

const card = () => screen.findByTestId("vault-consents-card");
const storingRow = () => screen.getByTestId("vault-consent-vault_storing");
const forwardingRow = () => screen.getByTestId("vault-consent-vault_forwarding");

describe("VaultConsentCard: when it shows", () => {
  it("shows nothing for an account that never agreed to the Vault", async () => {
    vi.mocked(getVaultConsentStatus).mockResolvedValue({ ...GIVEN, storing: "none", forwarding: "none", documents_left: 0 });
    const { container } = render(<VaultConsentCard />);
    await waitFor(() => expect(getVaultConsentStatus).toHaveBeenCalledTimes(1));
    expect(container).toBeEmptyDOMElement();
  });

  it("shows nothing when the status cannot be read (the page keeps working)", async () => {
    vi.mocked(getVaultConsentStatus).mockRejectedValue(new ApiError(500, {}));
    const { container } = render(<VaultConsentCard />);
    await waitFor(() => expect(getVaultConsentStatus).toHaveBeenCalledTimes(1));
    expect(container).toBeEmptyDOMElement();
  });

  it("lists both Vault consents with a Withdraw button each while given", async () => {
    vi.mocked(getVaultConsentStatus).mockResolvedValue(GIVEN);
    render(<VaultConsentCard />);
    expect(within(await card()).getByRole("heading", { level: 2, name: "Vault consents" })).toBeInTheDocument();
    expect(storingRow()).toHaveTextContent("Keep documents in your Vault");
    expect(storingRow()).toHaveTextContent("Agreed");
    expect(forwardingRow()).toHaveTextContent("Receive documents by email");
    expect(within(storingRow()).getByRole("button", { name: "Withdraw" })).toBeInTheDocument();
    expect(within(forwardingRow()).getByRole("button", { name: "Withdraw" })).toBeInTheDocument();
    expect(withdrawVaultConsent).not.toHaveBeenCalled();
  });
});

describe("VaultConsentCard: withdrawing the storing consent", () => {
  async function openDialog() {
    vi.mocked(getVaultConsentStatus).mockResolvedValue(GIVEN);
    render(<VaultConsentCard />);
    await card();
    fireEvent.click(within(storingRow()).getByRole("button", { name: "Withdraw" }));
    return screen.getByRole("dialog");
  }

  it("warns plainly that the documents are deleted permanently and that forwarding stops", async () => {
    const dialog = await openDialog();
    expect(dialog).toHaveTextContent("Withdrawing deletes your stored Vault documents permanently. This cannot be undone.");
    expect(dialog).toHaveTextContent("Email forwarding stops at once and your forwarding address stops working.");
  });

  it("cannot be confirmed until the user ticks that they understand", async () => {
    const dialog = await openDialog();
    const confirm = within(dialog).getByRole("button", { name: "Withdraw consent" });
    expect(confirm).toBeDisabled();
    fireEvent.click(within(dialog).getByRole("checkbox", { name: "I understand my Vault documents will be deleted permanently." }));
    expect(confirm).toBeEnabled();
  });

  it("keeps the documents 30 days by default, then shows the deletion date", async () => {
    const dialog = await openDialog();
    expect(within(dialog).getByRole("radio", { name: /Keep them for 30 days/ })).toBeChecked();
    vi.mocked(withdrawVaultConsent).mockResolvedValue(WITHDRAWN);
    fireEvent.click(within(dialog).getByRole("checkbox", { name: /I understand/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw consent" }));
    await waitFor(() => expect(withdrawVaultConsent).toHaveBeenCalledWith("vault_storing", false));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(screen.getByTestId("vault-delete-after")).toHaveTextContent("Your 4 Vault documents will be deleted for good on 15 Jan 2027.");
    expect(storingRow()).toHaveTextContent("Withdrawn");
    expect(within(storingRow()).queryByRole("button", { name: "Withdraw" })).not.toBeInTheDocument();
  });

  it("deletes now when the user chooses it", async () => {
    const dialog = await openDialog();
    vi.mocked(withdrawVaultConsent).mockResolvedValue({ ...WITHDRAWN, delete_after: null, documents_left: 0 });
    fireEvent.click(within(dialog).getByRole("radio", { name: "Delete them now" }));
    fireEvent.click(within(dialog).getByRole("checkbox", { name: /I understand/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw consent" }));
    await waitFor(() => expect(withdrawVaultConsent).toHaveBeenCalledWith("vault_storing", true));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(screen.queryByTestId("vault-delete-after")).not.toBeInTheDocument();
  });

  it("cancel changes nothing", async () => {
    const dialog = await openDialog();
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(withdrawVaultConsent).not.toHaveBeenCalled();
  });

  it("says so when the withdrawal fails and keeps the dialog open", async () => {
    const dialog = await openDialog();
    vi.mocked(withdrawVaultConsent).mockRejectedValue(new ApiError(500, {}));
    fireEvent.click(within(dialog).getByRole("checkbox", { name: /I understand/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw consent" }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("Could not withdraw your consent. Please try again.");
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });
});

describe("VaultConsentCard: withdrawing forwarding only", () => {
  it("says the Vault stays and sends the forwarding withdrawal", async () => {
    vi.mocked(getVaultConsentStatus).mockResolvedValue(GIVEN);
    vi.mocked(withdrawVaultConsent).mockResolvedValue({ ...GIVEN, forwarding: "withdrawn" });
    render(<VaultConsentCard />);
    await card();
    fireEvent.click(within(forwardingRow()).getByRole("button", { name: "Withdraw" }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("Documents already in your Vault stay.");
    expect(within(dialog).queryByRole("checkbox")).not.toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw consent" }));
    await waitFor(() => expect(withdrawVaultConsent).toHaveBeenCalledWith("vault_forwarding", false));
    await waitFor(() => expect(forwardingRow()).toHaveTextContent("Withdrawn"));
  });
});

describe("VaultConsentCard: during the 30 days", () => {
  it("offers to delete now, with its own confirm step", async () => {
    vi.mocked(getVaultConsentStatus).mockResolvedValue(WITHDRAWN);
    vi.mocked(deleteVaultDocumentsNow).mockResolvedValue({ deleted: 4 });
    render(<VaultConsentCard />);
    await card();
    expect(screen.getByTestId("vault-delete-after")).toHaveTextContent("You can still download them from the Vault until then.");
    fireEvent.click(screen.getByRole("button", { name: "Delete them now" }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("This deletes 4 documents permanently. This cannot be undone.");
    const confirm = within(dialog).getByRole("button", { name: "Delete now" });
    expect(confirm).toBeDisabled();
    fireEvent.click(within(dialog).getByRole("checkbox", { name: /I understand/ }));
    fireEvent.click(confirm);
    await waitFor(() => expect(deleteVaultDocumentsNow).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(screen.queryByTestId("vault-delete-after")).not.toBeInTheDocument());
  });

  it("explains a head-of-family hold and offers no deletion", async () => {
    vi.mocked(getVaultConsentStatus).mockResolvedValue({ ...WITHDRAWN, delete_after: null, on_hold: true });
    render(<VaultConsentCard />);
    await card();
    expect(storingRow()).toHaveTextContent("On hold after the change of head of family");
    expect(screen.queryByRole("button", { name: "Delete them now" })).not.toBeInTheDocument();
  });
});
