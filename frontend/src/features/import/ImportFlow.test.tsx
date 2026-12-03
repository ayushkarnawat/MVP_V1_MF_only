import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router";
import { ImportFlow } from "./ImportFlow";
import * as api from "./api";
import * as authApi from "../auth/api";
import { ApiError } from "./api";
import { familyPreview, person, preview, scheme } from "./testFixtures";
import { setCasResumeStep2, hasCasResumeStep2 } from "./casResumeState";
import type { ImportConfirmResponse } from "./types";

vi.mock("./api", async () => {
  const actual = await vi.importActual<typeof import("./api")>("./api");
  return {
    ...actual,
    parseImport: vi.fn(),
    confirmPeopleImport: vi.fn(),
    discardImportSession: vi.fn(),
    resolvePan: vi.fn(),
    resolveName: vi.fn(),
    resolveAddAsFamily: vi.fn(),
    acknowledgePrompt: vi.fn(),
    // The first Add data screen now waits for the server's answer about a waiting CAMS request.
    getPendingCamsRequest: vi.fn(async () => null),
  };
});

vi.mock("../auth/api", async () => {
  const actual = await vi.importActual<typeof import("../auth/api")>("../auth/api");
  return { ...actual, getHouseholdMembers: vi.fn(), listHouseholdMembers: vi.fn() };
});

// Stands in for the real dialog so the tests below can prove it never appears inside an import.
vi.mock("../dashboard/members/CompleteProfileDialog", () => ({
  CompleteProfileDialog: ({ member, onSaved, onClose }: { member: { name: string }; onSaved: (m: unknown) => void; onClose: () => void }) => (
    <div role="dialog" aria-label={`Complete profile for ${member.name}`}>
      <button type="button" onClick={onClose}>{`Skip ${member.name}`}</button>
      <button type="button" onClick={() => { onSaved(member); onClose(); }}>{`Save ${member.name}`}</button>
    </div>
  ),
}));

vi.mock("../legal/api", async () => {
  const actual = await vi.importActual<typeof import("../legal/api")>("../legal/api");
  const { DOCS } = await import("../legal/testFixtures");
  return { ...actual, getLegalDocuments: vi.fn(async () => DOCS) };
});

/** Ticks the PAN disclaimer once the legal documents have loaded. */
/** No tick box since 2026-10-07: waits until the PAN policy has loaded, which
 * is what enables Upload (its version is sent with the click). */
async function tickDisclaimer() {
  await waitFor(() => expect(screen.getByRole("button", { name: "privacy policy" })).toBeEnabled());
  await waitFor(() => expect(screen.getByRole("button", { name: /upload statement/i })).toBeEnabled());
}

async function uploadAFile() {
  // Wait for the first screen (the choice, or the upload form when the flow opened straight on it).
  await waitFor(() => expect(screen.queryByRole("button", { name: /already have a statement/i }) ?? screen.queryByLabelText(/cas pdf/i)).not.toBeNull());
  const uploadChoice = screen.queryByRole("button", { name: /already have a statement/i });
  if (uploadChoice) fireEvent.click(uploadChoice);
  const uploadTab = screen.queryByRole("tab", { name: /upload existing statement/i });
  if (uploadTab) fireEvent.click(uploadTab);
  const file = new File(["pdf-bytes"], "cas.pdf", { type: "application/pdf" });
  fireEvent.change(screen.getByLabelText(/cas pdf/i), { target: { files: [file] } });
  fireEvent.change(screen.getByLabelText(/pdf password/i), { target: { value: "secret" } });
  await tickDisclaimer();
  fireEvent.click(screen.getByRole("button", { name: /upload/i }));
}

const SINGLE = () => preview({ schemes: [scheme("m1", { person_key: "me" })] });

const RESULT: ImportConfirmResponse = {
  added: 3, skipped: 1, import_id: "imp1", warnings: [], upload_group_id: null,
  people: [{ person_key: "me", member_id: "m1", name: "Aditi Sharma", import_id: "imp1", added: 3, skipped: 1 }],
};

async function uploadSingle() {
  vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
  render(<ImportFlow householdMemberId="member-1" />);
  await uploadAFile();
  await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
}

describe("ImportFlow", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(api.confirmPeopleImport).mockResolvedValue(RESULT);
  });
  afterEach(() => {
    vi.clearAllMocks();
  });

  it("auto-confirms a single-person statement", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    const onDone = vi.fn();
    const { rerender } = render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ text: "3 transactions added · 1 already saved" }));
    rerender(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    expect(api.confirmPeopleImport).toHaveBeenCalledExactlyOnceWith(
      "s1", [{ person_key: "me", scheme_confirmations: [] }], {});
    expect(onDone).toHaveBeenCalledTimes(1);
    expect(screen.queryByText(/we found/i)).not.toBeInTheDocument();
    expect(screen.queryByText("Review your import")).not.toBeInTheDocument();
    expect(screen.queryByText(/import complete/i)).not.toBeInTheDocument();
  });

  it("keeps the selected file for a wrong password retry", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(
      new ApiError(422, { code: "wrong_password", message: "Incorrect PDF password." }),
    );
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => expect(screen.getByText(/incorrect pdf password/i)).toBeInTheDocument());
    expect(screen.getByText("cas.pdf")).toBeVisible();
    expect(screen.getByRole("button", { name: "Upload Statement" })).toBeEnabled();
  });

  it("confirms straight after the people popup", async () => {
    const p = familyPreview();
    p.people[1] = person("ramesh", "Person 2", { needs_name: true });
    vi.mocked(api.parseImport).mockResolvedValue(p);
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    const input = await screen.findByLabelText("Name for Person 2");
    expect(api.confirmPeopleImport).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Continue" })).toBeDisabled();
    fireEvent.change(input, { target: { value: "Meera Sharma" } });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalledExactlyOnceWith(
      "s1", [
        { person_key: "me", scheme_confirmations: [] },
        { person_key: "ramesh", name: "Meera Sharma", scheme_confirmations: [] },
      ], {}));
  });

  it("passes the household member id to parse", async () => {
    await uploadSingle();
    expect(api.parseImport).toHaveBeenCalledWith(expect.any(File), "secret", "member-1");
  });

  it("uses singular success text and clears CAS resume state", async () => {
    setCasResumeStep2("member-1");
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    vi.mocked(api.confirmPeopleImport).mockResolvedValue({ ...RESULT, added: 1, skipped: 0 });
    const onDone = vi.fn(() => expect(hasCasResumeStep2("member-1")).toBe(false));
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ text: "1 transaction added" }));
  });

  it("confirms both people together after Continue", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(
      familyPreview({
        schemes: [scheme("m1", { person_key: "me" }), scheme("r1", { person_key: "ramesh" })],
      }),
    );
    vi.mocked(api.confirmPeopleImport).mockResolvedValue({
      ...RESULT, added: 5, skipped: 0,
      people: [
        { person_key: "me", member_id: "m1", name: "Aditi Sharma", import_id: "i1", added: 3, skipped: 0 },
        { person_key: "ramesh", member_id: "m2", name: "Ramesh Sharma", import_id: "i2", added: 2, skipped: 0 },
      ],
    });
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();

    await waitFor(() => screen.getByText("We found 2 people in your statement"));
    expect(api.confirmPeopleImport).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    expect(api.confirmPeopleImport).toHaveBeenCalledTimes(1);
    expect(api.confirmPeopleImport).toHaveBeenCalledWith(
      "s1",
      [
        { person_key: "me", scheme_confirmations: [] },
        { person_key: "ramesh", scheme_confirmations: [] },
      ],
      {},
    );
    expect(screen.queryByText(/import complete/i)).not.toBeInTheDocument();
  });

  it("sends popup name edits and leaves an other-account person out", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(
      preview({
        schemes: [scheme("m1", { person_key: "me" }), scheme("k1", { person_key: "kiran" })],
        people: [
          person("me", "Aditi Sharma", { is_me: true, status: "me" }),
          person("kiran", "Kiran Sharma", { status: "other_account", pan_masked: "DL******6N" }),
        ],
      }),
    );
    vi.mocked(api.confirmPeopleImport).mockResolvedValue(RESULT);
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByText("We found 2 people in your statement"));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    expect(vi.mocked(api.confirmPeopleImport).mock.calls[0][1]).toEqual([
      { person_key: "me", scheme_confirmations: [] },
      { person_key: "kiran", include: false, scheme_confirmations: [] },
    ]);
  });

  it("shows the expiry banner once less than 5 minutes remain", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(
      familyPreview({ expires_at: new Date(Date.now() + 3 * 60 * 1000).toISOString() }),
    );
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await screen.findByText("We found 2 people in your statement");
    expect(screen.getByText("Your review closes in 5 minutes. Confirm imports to save it.")).toBeInTheDocument();
  });

  it("retry after a failed confirm", async () => {
    vi.mocked(api.confirmPeopleImport)
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(RESULT);
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();

    await waitFor(() => screen.getByText("We couldn’t finish the import"));
    expect(screen.getByText("Nothing was saved. Your review choices are still here.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ text: "3 transactions added · 1 already saved" }));
    expect(api.confirmPeopleImport).toHaveBeenCalledTimes(2);
    expect(vi.mocked(api.confirmPeopleImport).mock.calls[1]).toEqual(vi.mocked(api.confirmPeopleImport).mock.calls[0]);
  });

  it("a 422 confirm_invalid shows its message with Upload again instead of the retry loop", async () => {
    vi.mocked(api.confirmPeopleImport).mockRejectedValue(
      new ApiError(422, { code: "confirm_invalid", message: "Kiran is now on another Unifolio account. Upload the statement again." }),
    );
    await uploadSingle();

    await waitFor(() => screen.getByText("Kiran is now on another Unifolio account. Upload the statement again."));
    expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Upload again" }));
    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
    await waitFor(() => expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument());
  });

  it("C1 -> Cancel import -> C3 -> Cancel import discards the session", async () => {
    vi.mocked(api.confirmPeopleImport).mockRejectedValue(new TypeError("Failed to fetch"));
    await uploadSingle();
    await waitFor(() => screen.getByText("We couldn’t finish the import"));
    fireEvent.click(screen.getByRole("button", { name: "Cancel import" }));
    await waitFor(() => screen.getByText("Cancel this import?"));
    fireEvent.click(screen.getByRole("button", { name: "Cancel import" }));

    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
    await waitFor(() => expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument());
  });

  it("expired session returns to upload with banner", async () => {
    vi.mocked(api.confirmPeopleImport).mockRejectedValue(
      new ApiError(410, { code: "session_expired", message: "expired" }),
    );
    await uploadSingle();

    await waitFor(() => screen.getByText("Your upload timed out. Please upload again."));
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    await waitFor(() => expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument());
  });

  it("fallback dialog lists only unidentified funds", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(preview({ needs_review: true, schemes: [
      scheme("m1", { person_key: "me", identification: "verified" }),
      scheme("t2", { person_key: "me", name: "Mystery Fund", identification: "ask",
        candidates: [{ amfi_code: "123", name: "Mystery Fund - Direct" }] }),
    ] }));
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await screen.findByText("Mystery Fund");
    expect(screen.queryByText("Fund m1")).not.toBeInTheDocument();
    expect(screen.getAllByRole("combobox")).toHaveLength(1);
    expect(api.confirmPeopleImport).not.toHaveBeenCalled();
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "123" } });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalledWith("s1", [
      { person_key: "me", scheme_confirmations: [{ temp_id: "t2", amfi_code: "123" }] },
    ], {}));
  });

  it("closing the people popup asks C3 before cancelling", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(familyPreview());
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByText("We found 2 people in your statement"));
    fireEvent.click(screen.getByRole("button", { name: /close/i }));
    await waitFor(() => screen.getByText("Cancel this import?"));
    expect(screen.getByText("Your review choices for 2 people will be lost.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Cancel import" }));
    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
  });

  it("U2: adding the statement's person as a family member moves on to the review (UI round 2, change 5)", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(
      new ApiError(409, {
        code: "self_name_mismatch", message: "This statement is in a different name",
        session_id: "s1", details: { entered_name: "Aditi Rao", statement_name: "Aditi Sharma" },
      }),
    );
    vi.mocked(api.resolveAddAsFamily).mockResolvedValue(SINGLE());
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    expect(await screen.findByText("This is Aditi Rao’s account")).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Add Aditi Sharma as a family member" }));

    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    expect(api.resolveAddAsFamily).toHaveBeenCalledWith("s1");
    expect(api.resolveName).not.toHaveBeenCalled();
    expect(screen.queryByRole("button", { name: "Add Aditi Sharma as a family member" })).not.toBeInTheDocument();
  });

  it("U7: a statement wholly on another account can be included, giving one ribbon", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(
      new ApiError(409, {
        code: "cross_account_pan_blocked", message: "This statement belongs to another Unifolio account",
        session_id: "s1", details: { people: ["Kiran Sharma"] },
      }),
    );
    vi.mocked(api.acknowledgePrompt).mockResolvedValue(
      preview({
        schemes: [scheme("k1", { person_key: "kiran" })],
        people: [person("kiran", "Kiran Sharma", { status: "other_account", is_me: true })],
      }),
    );
    vi.mocked(api.confirmPeopleImport).mockResolvedValue(RESULT);
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByRole("button", { name: /include in family total/i }));
    fireEvent.click(screen.getByRole("button", { name: /include in family total/i }));

    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    expect(vi.mocked(api.confirmPeopleImport).mock.calls[0][1]).toEqual([
      { person_key: "kiran", include: true, scheme_confirmations: [] },
    ]);
  });

  it("U7 then the people popup: everyone on another account starts included", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(
      new ApiError(409, {
        code: "cross_account_pan_blocked", message: "This statement belongs to another Unifolio account",
        session_id: "s1", details: { people: ["Kiran Sharma", "Meera Sharma"] },
      }),
    );
    vi.mocked(api.acknowledgePrompt).mockResolvedValue(
      preview({
        schemes: [scheme("k1", { person_key: "kiran" }), scheme("m1", { person_key: "meera" })],
        people: [
          person("kiran", "Kiran Sharma", { status: "other_account", is_me: true }),
          person("meera", "Meera Sharma", { status: "other_account" }),
        ],
      }),
    );
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByRole("button", { name: /include in family total/i }));
    fireEvent.click(screen.getByRole("button", { name: /include in family total/i }));
    await waitFor(() => screen.getByText("We found 2 people in your statement"));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalledWith("s1", [
      { person_key: "kiran", include: true, scheme_confirmations: [] },
      { person_key: "meera", include: true, scheme_confirmations: [] },
    ], {}));
  });

  it.each(["pan_belongs_to_other_member", "pan_mismatch_for_member"])(
    "shows the legacy PAN popup on a %s upload and Change CAS file discards and returns to upload",
    async (code) => {
      vi.mocked(api.parseImport).mockRejectedValueOnce(
        new ApiError(409, { code, message: "Please choose Self's own CAS." }),
      );
      render(<ImportFlow householdMemberId="member-1" />);
      await uploadAFile();

      await waitFor(() => expect(screen.getByText("This PAN already exists")).toBeInTheDocument());
      fireEvent.click(screen.getByRole("button", { name: /change cas file/i }));

      await waitFor(() => expect(screen.queryByText("This PAN already exists")).not.toBeInTheDocument());
      expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument();
      expect(api.confirmPeopleImport).not.toHaveBeenCalled();
    },
  );

  it("U4 'The one I entered' discards the session and tells the upload form what to upload", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(
      new ApiError(409, {
        code: "member_pan_mismatch", message: "x", session_id: "s1",
        details: { member_name: "Ramesh Sharma", entered_pan_masked: "BX******8L", statement_pan_masked: "BX******9M" },
      }),
    );
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByText("This PAN doesn’t match what you entered"));
    fireEvent.click(screen.getByRole("button", { name: /the one i entered/i }));

    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
    await waitFor(() => expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument());
    expect(screen.getByText("Upload a statement that shows BX******8L for Ramesh Sharma")).toBeInTheDocument();
  });

  it("U12 'Keep the one I entered' actually drops the server session", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(
      new ApiError(409, {
        code: "member_pan_mismatch", message: "x", session_id: "s1",
        details: { member_name: "Ramesh Sharma", entered_pan_masked: "BX******8L", statement_pan_masked: "BX******9M" },
      }),
    );
    vi.mocked(api.resolvePan).mockRejectedValue(
      new ApiError(409, {
        code: "statement_pan_on_other_account", message: "x", session_id: "s1",
        details: { member_name: "Ramesh Sharma", entered_pan_masked: "BX******8L", statement_pan_masked: "BX******9M" },
      }),
    );
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByText("This PAN doesn’t match what you entered"));
    fireEvent.click(screen.getByRole("button", { name: /the one on this statement/i }));
    await waitFor(() => screen.getByText("We can’t switch Ramesh Sharma to this PAN"));
    fireEvent.click(screen.getByRole("button", { name: "Keep the one I entered" }));

    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
    await waitFor(() => expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument());
  });

  it("name notices run again after a discard and re-upload (PromptHost is keyed per session)", async () => {
    const withNotice = (id: string) =>
      preview({
        session_id: id,
        schemes: [scheme("m1", { person_key: "me" })],
        name_notices: [{
          person_key: "me", member_id: "mem1", current_name: "Aditi Sharma",
          statement_name: "ADITI S SHARMA", kind: "update", first_upload: false,
        }],
      });
    vi.mocked(api.parseImport).mockResolvedValueOnce(withNotice("s1")).mockResolvedValueOnce(withNotice("s2"));
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByText("The name on this statement is a little different"));
    // × = cancel: discards and returns to the upload form.
    fireEvent.click(screen.getByRole("button", { name: /close/i }));
    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
    await waitFor(() => screen.getByLabelText(/cas pdf/i));

    await uploadAFile();
    await waitFor(() => screen.getByText("The name on this statement is a little different"));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
  });

  it("sends a name-notice 'ask' answer as accept_name_update", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(
      preview({
        name_notices: [{
          person_key: "me", member_id: "mem1", current_name: "Aditi Sharma",
          statement_name: "ADITI KARNAWAT", kind: "ask", first_upload: false,
        }],
      }),
    );
    vi.mocked(api.confirmPeopleImport).mockResolvedValue(RESULT);
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    await waitFor(() => screen.getByRole("button", { name: "Update" }));
    fireEvent.click(screen.getByRole("button", { name: "Update" }));
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    expect(vi.mocked(api.confirmPeopleImport).mock.calls[0][1]).toEqual([
      { person_key: "me", accept_name_update: true, scheme_confirmations: [] },
    ]);
  });

  it("fallback cancellation asks first and Keep reviewing preserves choices", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(preview({ needs_review: true, schemes: [
      scheme("t2", { person_key: "me", identification: "ask" }),
    ] }));
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    fireEvent.change(await screen.findByRole("combobox"), { target: { value: "__unlisted__" } });
    fireEvent.click(screen.getByRole("button", { name: /close/i }));
    await screen.findByText("Cancel this import?");
    fireEvent.click(screen.getByRole("button", { name: "Keep reviewing" }));
    await waitFor(() => expect(screen.queryByText("Cancel this import?")).not.toBeInTheDocument());
    expect(screen.getByRole("combobox")).toHaveValue("__unlisted__");
    expect(api.discardImportSession).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /close/i }));
    fireEvent.click(await screen.findByRole("button", { name: "Cancel import" }));
    await waitFor(() => expect(api.discardImportSession).toHaveBeenCalledWith("s1"));
  });

  it("sends family success notice details followed by warnings", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(familyPreview());
    vi.mocked(api.confirmPeopleImport).mockResolvedValue({
      ...RESULT, added: 12, skipped: 2, warnings: ["History starts mid-year."],
      people: [
        { ...RESULT.people[0], added: 3, skipped: 0 },
        { ...RESULT.people[0], person_key: "ramesh", name: "Ramesh Sharma", added: 9, skipped: 2 },
      ],
    });
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    fireEvent.click(await screen.findByRole("button", { name: "Continue" }));
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({
      text: "12 transactions added · 2 already saved",
      details: ["Aditi Sharma: 3 added", "Ramesh Sharma: 9 added, 2 already saved", "History starts mid-year."],
      // QA fixes, A1: the structured fields the notice card reads
      members: [{ name: "Aditi Sharma", added: 3, skipped: 0 }, { name: "Ramesh Sharma", added: 9, skipped: 2 }],
      warnings: ["History starts mid-year."],
    }));
  });

  it("closes an already imported review with the generic dashboard notice", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    vi.mocked(api.confirmPeopleImport).mockRejectedValue(new ApiError(409, { code: "already_imported", message: "This statement was already imported" }));
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    await waitFor(() => expect(api.confirmPeopleImport).toHaveBeenCalled());
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ text: "This statement was already imported" }));
    expect(onDone).toHaveBeenCalledTimes(1);
  });

  it("maps the waiting default to upload, hides it during parsing and preserves its password retry", async () => {
    let rejectParse!: (error: unknown) => void;
    vi.mocked(api.parseImport).mockReturnValue(new Promise((_, reject) => { rejectParse = reject; }));
    render(<ImportFlow householdMemberId="member-1" defaultTab="waiting" />);
    expect(await screen.findByRole("heading", { name: "Upload your statement" })).toBeVisible();
    expect(screen.queryByText("Waiting for CAMS email")).not.toBeInTheDocument();
    const file = new File(["pdf"], "waiting.pdf", { type: "application/pdf" });
    fireEvent.change(screen.getByLabelText("CAS PDF"), { target: { files: [file] } });
    await tickDisclaimer();
    fireEvent.click(screen.getByRole("button", { name: "Upload Statement" }));
    await screen.findByText("Importing Mutual Fund Statement");
    expect(screen.queryByRole("button", { name: "Upload Statement" })).not.toBeInTheDocument();
    rejectParse(new ApiError(422, { code: "wrong_password", message: "That password didn’t open the file." }));
    await screen.findByText("That password didn’t open the file.");
    expect(screen.getByText("waiting.pdf")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Upload Statement" })).toBeEnabled();
  });

  it("opens the existing CAMS request path from a scanned PDF error", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(new ApiError(422, { code: "scanned_pdf", message: "We can’t read this PDF." }));
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    fireEvent.click(await screen.findByRole("button", { name: "Request CAS from CAMS" }));
    await screen.findByRole("heading", { name: "Request from CAMS" });
  });

  it("shows a generic message on a parse network failure", async () => {
    vi.mocked(api.parseImport).mockRejectedValue(new TypeError("Failed to fetch"));
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    expect(await screen.findByText(/couldn[’']t reach the server/i)).toBeInTheDocument();
  });

  it("retries fallback confirmation with the chosen fund unchanged", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(preview({ needs_review: true, schemes: [
      scheme("t2", { person_key: "me", identification: "ask",
        candidates: [{ amfi_code: "123", name: "Mystery Fund - Direct" }] }),
    ] }));
    let reject!: (reason: unknown) => void;
    vi.mocked(api.confirmPeopleImport)
      .mockReturnValueOnce(new Promise((_, fail) => { reject = fail; }))
      .mockResolvedValueOnce(RESULT);
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    fireEvent.change(await screen.findByRole("combobox"), { target: { value: "123" } });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    await screen.findByText("Importing Mutual Fund Statement");
    await act(() => reject(new TypeError("Failed to fetch")));
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(api.confirmPeopleImport).toHaveBeenCalledTimes(2);
    expect(vi.mocked(api.confirmPeopleImport).mock.calls[1]).toEqual(vi.mocked(api.confirmPeopleImport).mock.calls[0]);
    expect(vi.mocked(api.confirmPeopleImport).mock.calls[1][1][0].scheme_confirmations)
      .toEqual([{ temp_id: "t2", amfi_code: "123" }]);
  });

  it("resolves a 409 returned by confirm and confirms the resolved preview", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    vi.mocked(api.confirmPeopleImport)
      .mockRejectedValueOnce(new ApiError(409, { code: "self_name_mismatch", message: "m",
        session_id: "s1", details: { entered_name: "Aditi Rao", statement_name: "Aditi Sharma" } }))
      .mockResolvedValueOnce(RESULT);
    vi.mocked(api.resolveAddAsFamily).mockResolvedValue(SINGLE());
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    fireEvent.click(await screen.findByRole("button", { name: "Add Aditi Sharma as a family member" }));
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(api.confirmPeopleImport).toHaveBeenCalledTimes(2);
  });

  it("returns to upload when the session expires while the people popup is open", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(familyPreview());
    vi.mocked(api.confirmPeopleImport).mockRejectedValue(new ApiError(410, { code: "session_expired", message: "expired" }));
    render(<ImportFlow householdMemberId="member-1" />);
    await uploadAFile();
    fireEvent.click(await screen.findByRole("button", { name: "Continue" }));
    await screen.findByText("Your upload timed out. Please upload again.");
    expect(screen.getByLabelText(/cas pdf/i)).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

});
const NEW_FUND = {
  scheme_id: "s1", scheme_name: "Alpha Flexi Cap Fund", amc_name: "Alpha Mutual Fund", invested_amount: "150000.00",
  latest_transaction_date: "2026-10-28", transaction_count: 1,
  transactions: [{ date: "2026-10-28", type: "PURCHASE", amount: "150000.00", units: "1000.0000" }],
};

describe("ImportFlow: new funds in the notice (UI round 2, change 8)", () => {
  it("hands the new funds of an in-app import to the notice", async () => {
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    vi.mocked(api.confirmPeopleImport).mockResolvedValue({ ...RESULT, added: 5, skipped: 0, people: [{ ...RESULT.people[0], added: 5, skipped: 0, new_funds: [NEW_FUND] }] });
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({
      text: "Import complete · 1 new fund, 5 transactions added",
      details: ["New funds: Alpha Flexi Cap Fund"],
      newFunds: [NEW_FUND],
      counts: { newFunds: 1, added: 5, skipped: 0 },
    }));
  });
});

const profileMember = (id: string, name: string) => ({
  id, name, relationship: null, relationship_other_label: null, origin: "statement", pan_masked: null, phone_number: null,
  email: null, name_from_statement: true, pan_conflict: null, pan_editable: true, profile_completion: 40, missing_fields: ["relationship"],
});

// 4 Nov 2026 QA: the Complete profile dialog must never appear inside an import. Onboarding
// and every import (plain, add-as-family, from inside the app) go straight to onDone after the
// "N people found" and importing steps; the profile is completed later from the "N% complete"
// pill and Profile > Family (their own tests live with MemberBanners and FamilyPage).
describe("ImportFlow: no Complete profile dialog after the import", () => {
  const confirmedWith = (created: Array<boolean | undefined>): ImportConfirmResponse => ({
    ...RESULT,
    people: created.map((flag, index) => ({
      person_key: `p${index}`, member_id: `m-new${index}`, name: index === 0 ? "Ramesh Sharma" : "Priya Sharma",
      import_id: `imp${index}`, added: 1, skipped: 0, ...(flag === undefined ? {} : { created: flag }),
    })),
  });
  const run = async (result: ImportConfirmResponse) => {
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    vi.mocked(api.confirmPeopleImport).mockResolvedValue(result);
    const onDone = vi.fn();
    render(<ImportFlow householdMemberId="member-1" onDone={onDone} />);
    await uploadAFile();
    return onDone;
  };
  beforeEach(() => {
    vi.mocked(authApi.getHouseholdMembers).mockReset();
    vi.mocked(authApi.getHouseholdMembers).mockResolvedValue([profileMember("m-new0", "Ramesh Sharma"), profileMember("m-new1", "Priya Sharma"), profileMember("member-1", "Asha Rao")] as never);
  });

  it("finishes straight away, with no profile dialog, when the import created members", async () => {
    const onDone = await run(confirmedWith([true, true]));
    await waitFor(() => expect(onDone).toHaveBeenCalledTimes(1));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByRole("button", { name: /^(Skip|Save) / })).toBeNull();
  });
  it("does not even load the member list to ask about new members", async () => {
    const onDone = await run(confirmedWith([true, true]));
    await waitFor(() => expect(onDone).toHaveBeenCalledTimes(1));
    expect(authApi.getHouseholdMembers).not.toHaveBeenCalled();
  });
  it("finishes the same way when only some members were created", async () => {
    const onDone = await run(confirmedWith([false, true]));
    await waitFor(() => expect(onDone).toHaveBeenCalledTimes(1));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("finishes the same way when no member was created (an old response has no created flag)", async () => {
    const onDone = await run(confirmedWith([undefined, false]));
    await waitFor(() => expect(onDone).toHaveBeenCalledTimes(1));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("hands onDone the import notice, unchanged", async () => {
    const onDone = await run(confirmedWith([true]));
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ text: "3 transactions added · 1 already saved" }));
  });
});

describe("Journal wiring: import summary in the host", () => {
  it.each([
    { first_import: false, count: 1, visible: true },
    { first_import: true, count: 1, visible: false },
    { first_import: false, count: 0, visible: false },
  ])("first=$first_import count=$count visible=$visible", async ({ first_import, count, visible }) => {
    vi.mocked(api.parseImport).mockResolvedValue(SINGLE());
    const result = { ...RESULT, journal: [{ member_id: "m1", first_import, count, kinds: ["new_fund"] }] };
    vi.mocked(api.confirmPeopleImport).mockResolvedValue(result);
    const onDone = vi.fn();
    render(<MemoryRouter><ImportFlow householdMemberId="member-1" onDone={onDone} /></MemoryRouter>);
    await uploadAFile();
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    if (visible) {
      expect(await screen.findByTestId("mf-02-import-line")).toHaveTextContent("1 things worth noting from this statement");
      expect(screen.getByRole("link", { name: "Open Journal" })).toHaveAttribute("href", "/portfolio/mutual-funds/journal");
    } else {
      expect(screen.queryByTestId("mf-02-import-line")).not.toBeInTheDocument();
    }
  });
});
