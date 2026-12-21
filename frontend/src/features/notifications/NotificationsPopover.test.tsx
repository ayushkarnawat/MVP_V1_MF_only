import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "./api";
import { BellButton } from "./BellButton";
import { NotificationsPopover } from "./NotificationsPopover";
import { fxBellFour } from "./fixtures";

const { navigate } = vi.hoisted(() => ({ navigate: vi.fn() }));
vi.mock("../../shell/nav/useAppNavigate", () => ({ useAppNavigate: () => navigate }));
vi.mock("../auth/session", () => ({ getToken: () => "popover-token" }));
vi.mock("./api");
beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-12-01T12:00:00+05:30"));
  vi.mocked(api.listNotifications).mockResolvedValue(structuredClone(fxBellFour));
  vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 2 });
  vi.mocked(api.markRead).mockResolvedValue();
  vi.mocked(api.markAllRead).mockResolvedValue();
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.resetAllMocks(); });
async function openBell() {
  render(<MemoryRouter><BellButton /></MemoryRouter>);
  await screen.findByTestId("mf-nt-bell-count");
  fireEvent.click(screen.getByTestId("mf-nt-bell"));
  return screen.findByTestId("mf-nt-popover");
}

describe("NotificationsPopover", () => {
  it("renders the four exact mockup messages and times, with bold unread titles and only two dots", async () => {
    await openBell();
    const rows = await screen.findAllByTestId("mf-nt-item");
    const titles = ["Asha has no statement yet", "A locked PDF arrived in your Vault", "Your tax report for 2026-27 is ready", 'Review date: "Alpha manager change"'];
    const bodies = ["Add one to see her funds in your totals.", "Enter its password to file it.", "Downloaded, and kept in Vault › Reports.", "Your note from 2 Oct comes back with what changed since."];
    const times = ["2 h ago", "Yesterday", "28 Nov", "26 Nov"];
    expect(rows).toHaveLength(4);
    rows.forEach((row, index) => {
      const title = within(row).getByText(titles[index]);
      expect(within(row).getByText(bodies[index])).toBeInTheDocument();
      expect(within(row).getByText(times[index])).toBeInTheDocument();
      if (index < 2) {
        expect(title).toHaveClass("font-bold");
        expect(title).toHaveAttribute("data-unread", "true");
        expect(within(row).getByTestId("mf-nt-item-unread-dot")).toHaveAttribute("aria-hidden", "true");
      } else expect(within(row).queryByTestId("mf-nt-item-unread-dot")).not.toBeInTheDocument();
    });
  });
  it("marks all as read and removes unread dots and the bell count", async () => {
    await openBell();
    vi.mocked(api.listNotifications).mockResolvedValue(fxBellFour.map(item => ({ ...item, read_at: "2026-12-01T06:30:00Z" })));
    vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 0 });
    fireEvent.click(screen.getByTestId("mf-nt-mark-all"));
    await waitFor(() => expect(api.markAllRead).toHaveBeenCalledOnce());
    await waitFor(() => expect(screen.queryAllByTestId("mf-nt-item-unread-dot")).toHaveLength(0));
    expect(screen.queryByTestId("mf-nt-bell-count")).not.toBeInTheDocument();
  });
  it.each([["mf-nt-see-all", "/notifications"], ["mf-nt-settings", "/profile/settings/notifications"]])("opens %s at its route", async (id, path) => {
    await openBell();
    fireEvent.click(screen.getByTestId(id));
    expect(navigate).toHaveBeenCalledWith(path);
  });
  it("waits for markRead before navigating to an item's link", async () => {
    let finish!: () => void;
    vi.mocked(api.markRead).mockReturnValue(new Promise<void>(resolve => { finish = resolve; }));
    await openBell();
    fireEvent.click(screen.getByText("Asha has no statement yet"));
    expect(api.markRead).toHaveBeenCalledWith(fxBellFour[0].id);
    expect(navigate).not.toHaveBeenCalled();
    finish();
    await waitFor(() => expect(navigate).toHaveBeenCalledWith(fxBellFour[0].link));
  });
  it("shows an empty state without a mark-all action", () => {
    render(<MemoryRouter><NotificationsPopover items={[]} onMarkAll={vi.fn()} onOpen={vi.fn()} /></MemoryRouter>);
    expect(screen.getByTestId("mf-nt-empty")).toHaveTextContent("No notifications yet");
    expect(screen.queryByTestId("mf-nt-mark-all")).not.toBeInTheDocument();
  });
});
