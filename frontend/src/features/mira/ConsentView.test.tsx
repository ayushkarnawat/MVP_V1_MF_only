import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { ConsentView } from "./ConsentView";
import * as miraApi from "./miraApi";
import type { MiraStatus } from "./types";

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
  questions_left: 60,
  popup: false,
  name: "Asha",
};

beforeEach(() => {
  vi.restoreAllMocks();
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

    fireEvent.click(screen.getByRole("button", { name: "Agree and start" }));

    await waitFor(() => expect(onAgreed).toHaveBeenCalledWith(AGREED_STATUS));
    expect(putConsent).toHaveBeenCalledTimes(1);
    expect(putConsent).toHaveBeenCalledWith("mira", true);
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

    fireEvent.click(screen.getByRole("button", { name: "Agree and start" }));

    await waitFor(() => expect(journalSwitch).toHaveAttribute("aria-checked", "false"));
    expect(screen.getByRole("alert")).toHaveTextContent("Journal consent text is not published yet.");
    expect(onShowToast).toHaveBeenCalledWith("Journal consent text is not published yet.");
  });
});
