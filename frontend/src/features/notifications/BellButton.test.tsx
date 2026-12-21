import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "./api";
import { BellButton } from "./BellButton";
import { fxBellFour } from "./fixtures";

vi.mock("./api");
vi.mock("../auth/session", () => ({ getToken: () => "bell-token" }));
vi.mock("../../shell/nav/useAppNavigate", () => ({ useAppNavigate: () => vi.fn() }));
beforeEach(() => {
  vi.mocked(api.listNotifications).mockResolvedValue(fxBellFour);
  vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 2 });
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });

describe("BellButton", () => {
  it("labels the bell, shows two unread, opens the popover and restores focus on Escape", async () => {
    render(<MemoryRouter><BellButton /></MemoryRouter>);
    const bell = screen.getByTestId("mf-nt-bell");
    expect(bell).toHaveAttribute("aria-label", "Notifications");
    expect(await screen.findByTestId("mf-nt-bell-count")).toHaveTextContent(/^2$/);
    fireEvent.click(bell);
    expect(await screen.findByTestId("mf-nt-popover")).toBeInTheDocument();
    expect(bell).toHaveAttribute("aria-expanded", "true");
    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => expect(screen.queryByTestId("mf-nt-popover")).not.toBeInTheDocument());
    expect(bell).toHaveFocus();
  });
  it("omits the badge with zero unread", async () => {
    vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 0 });
    vi.mocked(api.listNotifications).mockResolvedValue(fxBellFour.map(item => ({ ...item, read_at: "2026-12-01T06:30:00Z" })));
    render(<MemoryRouter><BellButton /></MemoryRouter>);
    fireEvent.click(screen.getByTestId("mf-nt-bell"));
    expect(await screen.findAllByTestId("mf-nt-item")).toHaveLength(4);
    expect(screen.queryByTestId("mf-nt-bell-count")).not.toBeInTheDocument();
    expect(screen.queryAllByTestId("mf-nt-item-unread-dot")).toHaveLength(0);
    expect(screen.queryByTestId("mf-nt-mark-all")).not.toBeInTheDocument();
  });
  it("caps the count above nine", async () => {
    vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 12 });
    render(<MemoryRouter><BellButton /></MemoryRouter>);
    expect(await screen.findByTestId("mf-nt-bell-count")).toHaveTextContent(/^9\+$/);
  });
});
