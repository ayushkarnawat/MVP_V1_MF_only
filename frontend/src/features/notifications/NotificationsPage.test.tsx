import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "./api";
import { fxPageFive } from "./fixtures";
import { NotificationsPage } from "./NotificationsPage";

vi.mock("./api");
vi.mock("../auth/session", () => ({ getToken: () => "page-token" }));
vi.mock("../../shell/nav/useAppNavigate", () => ({ useAppNavigate: () => vi.fn() }));
beforeEach(() => {
  vi.mocked(api.listNotifications).mockResolvedValue(structuredClone(fxPageFive));
  vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 2 });
  vi.mocked(api.markAllRead).mockResolvedValue();
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });
const mount = () => render(<MemoryRouter><NotificationsPage /></MemoryRouter>);

describe("NotificationsPage", () => {
  it("shows the 90-day header, five items, standard line and no kind control", async () => {
    mount();
    expect(screen.getByRole("heading", { name: "Notifications" })).toBeInTheDocument();
    expect(screen.getByText("The last 90 days. Required account and security emails are not listed here.")).toBeInTheDocument();
    expect(await screen.findAllByTestId("mf-nt-page-item")).toHaveLength(5);
    expect(screen.getByTestId("mf-nt-page")).toBeInTheDocument();
    for (const item of fxPageFive) {
      expect(screen.getByText(item.title)).toBeInTheDocument();
      expect(screen.getByText(item.body)).toBeInTheDocument();
    }
    expect(screen.getByText("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.")).toBeInTheDocument();
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /kind/i })).not.toBeInTheDocument();
  });
  it("filters to two unread items, and All restores the five", async () => {
    mount();
    const unread = await screen.findByTestId("mf-nt-filter-unread");
    await waitFor(() => expect(unread).toHaveTextContent("Unread (2)"));
    fireEvent.click(unread);
    expect(unread).toHaveAttribute("aria-pressed", "true");
    expect(screen.getAllByTestId("mf-nt-page-item")).toHaveLength(2);
    expect(screen.queryByText("Priya's MF Central fetch finished")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("mf-nt-filter-all"));
    expect(screen.getAllByTestId("mf-nt-page-item")).toHaveLength(5);
  });
  it("marks the page read and clears the unread count", async () => {
    mount();
    await screen.findAllByTestId("mf-nt-page-item");
    vi.mocked(api.listNotifications).mockResolvedValue(fxPageFive.map(item => ({ ...item, read_at: "2026-12-01T06:30:00Z" })));
    vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 0 });
    fireEvent.click(screen.getByTestId("mf-nt-page-mark-all"));
    await waitFor(() => expect(api.markAllRead).toHaveBeenCalledOnce());
    await waitFor(() => expect(screen.getByTestId("mf-nt-filter-unread")).toHaveTextContent("Unread (0)"));
  });
  it("offers Try again after a load failure and reloads", async () => {
    vi.mocked(api.listNotifications).mockRejectedValueOnce(new Error("offline"));
    mount();
    expect(await screen.findByText("Notifications could not be loaded.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findAllByTestId("mf-nt-page-item")).toHaveLength(5);
  });
  it("shows the page empty state", async () => {
    vi.mocked(api.listNotifications).mockResolvedValue([]);
    vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 0 });
    mount();
    expect(await screen.findByTestId("mf-nt-page-empty")).toHaveTextContent("No notifications yet");
  });
});
