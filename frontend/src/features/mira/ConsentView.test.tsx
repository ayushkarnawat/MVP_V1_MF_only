import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { ConsentView } from "./ConsentView";
import * as miraApi from "./miraApi";
import type { ConsentText, MiraStatus } from "./types";

const TEXTS: ConsentText[] = [
  { key: "mira", version: "3", title: "Mira may read your portfolio", body: "What it reads: your funds.\nWhat is kept: your questions for 24 hours." },
  { key: "mira_journal", version: "1", title: "Mira may read your Journal notes", body: "Your own words." },
  { key: "mira_vault", version: "2", title: "Mira may read your Vault documents", body: "Only when you ask." },
];

const agreeButton = async () => {
  const button = screen.getByRole("button", { name: "Agree and start" });
  await waitFor(() => expect(button).toBeEnabled());
  return button;
};

const AGREED_STATUS: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-29",
    mira_journal: null,
    mira_vault: null,
    mira_voice: null,
    mira_pictures: null,
    mira_training: null,
  },
  suggestions: false,
  voice: false,
  pictures: false,
  questions_left: 60, saved_chats_days: null, remember_facts: true, offer: [],
  popup: false,
  name: "Asha",
};

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue(TEXTS);
});

afterEach(() => {
  cleanup();
});

describe("ConsentView", () => {
  it("nothing is ticked beforehand", () => {
    render(
      <ConsentView
        userName="Asha"
        onAgreed={vi.fn()}
        onDecline={vi.fn()}
      />,
    );
    const switches = screen.getAllByRole("switch");
    expect(switches).toHaveLength(2);
    for (const sw of switches) {
      expect(sw).toHaveAttribute("aria-checked", "false");
    }
  });

  it("agrees and calls onAgreed without closing", async () => {
    const putConsent = vi.spyOn(miraApi, "putConsent").mockResolvedValue(AGREED_STATUS);
    const onAgreed = vi.fn();
    const onDecline = vi.fn();

    render(
      <ConsentView
        userName="Asha"
        onAgreed={onAgreed}
        onDecline={onDecline}
      />,
    );

    fireEvent.click(await agreeButton());

    await waitFor(() => expect(onAgreed).toHaveBeenCalledWith(AGREED_STATUS));
    expect(putConsent).toHaveBeenCalledTimes(1);
    expect(putConsent).toHaveBeenCalledWith("mira", true, "3");
    expect(onDecline).not.toHaveBeenCalled();
  });

  it("a failed save for an optional switch puts the switch back and shows server message", async () => {
    vi.spyOn(miraApi, "putConsent")
      .mockResolvedValueOnce(AGREED_STATUS)
      .mockRejectedValueOnce(new ApiError(403, { code: "consent_needed", message: "Journal consent text is not published yet." }));
    const onAgreed = vi.fn();
    const onShowToast = vi.fn();

    render(
      <ConsentView
        userName="Asha"
        onAgreed={onAgreed}
        onDecline={vi.fn()}
        onShowToast={onShowToast}
      />,
    );

    const journalSwitch = screen.getByRole("switch", { name: "Your Journal notes" });
    fireEvent.click(journalSwitch);
    expect(journalSwitch).toHaveAttribute("aria-checked", "true");

    fireEvent.click(await agreeButton());

    await waitFor(() => expect(journalSwitch).toHaveAttribute("aria-checked", "false"));
    expect(screen.getByRole("alert")).toHaveTextContent("Journal consent text is not published yet.");
    expect(onShowToast).toHaveBeenCalledWith("Journal consent text is not published yet.");
  });

  it("the full notice is the published text, and without it there is nothing to agree to", async () => {
    const texts = vi.spyOn(miraApi, "getConsentTexts").mockRejectedValueOnce(new Error("offline"));
    const putConsent = vi.spyOn(miraApi, "putConsent").mockResolvedValue(AGREED_STATUS);
    render(<ConsentView userName="Asha" onAgreed={vi.fn()} onDecline={vi.fn()} />);

    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    await agreeButton();
    expect(texts).toHaveBeenCalledTimes(2);
    expect(putConsent).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Read the full notice" }));
    expect(screen.getByText("What is kept: your questions for 24 hours.")).toBeInTheDocument();
    expect(screen.getByText("Mira may read your Vault documents")).toBeInTheDocument();
  });
});
