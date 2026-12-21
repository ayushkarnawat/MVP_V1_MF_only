import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "./api";
import { fxReminderMembers, fxSettings } from "./fixtures";
import { NotificationsSettingsPanel } from "./NotificationsSettingsPanel";

vi.mock("./api");
beforeEach(() => {
  vi.mocked(api.getPreferences).mockResolvedValue(structuredClone(fxSettings));
  vi.mocked(api.getReminderSettings).mockResolvedValue(structuredClone(fxReminderMembers));
  vi.mocked(api.putPreferences).mockResolvedValue(structuredClone(fxSettings));
  vi.mocked(api.putReminderMember).mockResolvedValue();
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });
async function mount() {
  render(<NotificationsSettingsPanel />);
  await screen.findByTestId("mf-nt-settings-row-monthly_reminder");
}

describe("NotificationsSettingsPanel", () => {
  it("renders the nine rows in mockup order, exact labels, sub-lines and switch states", async () => {
    await mount();
    expect(screen.getByTestId("mf-nt-settings-page")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Notifications" })).toBeInTheDocument();
    expect(screen.getByText("Emails go to Rahul (Head of Family). At most one reminder-type email a week; nothing between 9 pm and 8 am.")).toBeInTheDocument();
    const labels = ["Monthly update reminder", "Members with no statement yet", "Journal review dates", "Reports ready", "Statement requests and arrivals (Vault)", "Folio health", "Tax: lots turning long-term, year end", "Top-3 fund changes", "Sign-in codes, account and security"];
    const subs = ["On the 10th, only if someone is due", "Inside the monthly email", null, "Email only if you left the page", null, "Inside the monthly email", null, "Inside the monthly email", "Required: these can't be turned off"];
    const rows = screen.getAllByTestId(/^mf-nt-settings-row-/);
    expect(rows).toHaveLength(9);
    rows.forEach((row, index) => {
      expect(row).toHaveAttribute("data-testid", `mf-nt-settings-row-${fxSettings.kinds[index].kind}`);
      expect(within(row).getByText(labels[index])).toBeInTheDocument();
      if (subs[index]) expect(within(row).getByText(subs[index]!)).toBeInTheDocument();
    });
    for (const preference of fxSettings.kinds.filter(item => !item.required)) {
      for (const [channel, checked] of [["app", preference.in_app], ["email", preference.email]] as const) {
        const control = screen.getByTestId(`mf-nt-switch-${preference.kind}-${channel}`);
        expect(control).toHaveAttribute("role", "switch");
        expect(control).toHaveAttribute("aria-checked", String(checked));
      }
    }
    const required = screen.getByTestId("mf-nt-settings-row-security_account");
    expect(within(required).getByText("—")).toBeInTheDocument();
    expect(within(required).getByTestId("mf-nt-required-chip")).toHaveTextContent("Always");
    expect(within(required).queryByRole("switch")).not.toBeInTheDocument();
    expect(screen.getByText("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.")).toBeInTheDocument();
  });
  it("sends only the changed kind when an email switch is toggled", async () => {
    await mount();
    fireEvent.click(screen.getByTestId("mf-nt-switch-monthly_reminder-email"));
    await waitFor(() => expect(api.putPreferences).toHaveBeenCalledWith({ kinds: [{ kind: "monthly_reminder", in_app: true, email: false, can_turn_off: true, required: false }] }));
  });
  it("optimistically switches off, then reverts a failed save with a useful message", async () => {
    let reject!: (error: Error) => void;
    vi.mocked(api.putPreferences).mockReturnValue(new Promise((_, fail) => { reject = fail; }));
    await mount();
    const control = screen.getByTestId("mf-nt-switch-monthly_reminder-email");
    fireEvent.click(control);
    expect(control).toHaveAttribute("aria-checked", "false");
    reject(new Error("offline"));
    expect(await screen.findByText("Could not save. Try again.")).toBeInTheDocument();
    expect(control).toHaveAttribute("aria-checked", "true");
  });
  it("toggles each reminder chip through the member endpoint", async () => {
    await mount();
    expect(screen.getByText("Remind me about")).toBeInTheDocument();
    for (const member of fxReminderMembers.members) {
      const chip = screen.getByTestId(`mf-nt-remind-chip-${member.member_id}`);
      expect(chip).toHaveTextContent(member.name);
      expect(chip).toHaveAttribute("aria-pressed", "true");
      fireEvent.click(chip);
      await waitFor(() => expect(api.putReminderMember).toHaveBeenCalledWith(member.member_id, { on: false }));
      await waitFor(() => expect(chip).toHaveAttribute("aria-pressed", "false"));
    }
  });
  it("sends a pause date through preferences without changing any kind", async () => {
    await mount();
    expect(screen.getByText("Pause reminders")).toBeInTheDocument();
    const date = screen.getByTestId("mf-nt-pause-input");
    expect(date).toHaveAttribute("type", "date");
    expect(date).toHaveAttribute("placeholder", "Until… (pick a date)");
    fireEvent.change(date, { target: { value: "2026-12-15" } });
    await waitFor(() => expect(api.putPreferences).toHaveBeenCalledWith({ snooze_until: "2026-12-15" }));
  });
});
