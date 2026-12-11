import { screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "../testing";
import * as api from "../../features/notifications/api";
import { fxReminderMembers, fxSettings } from "../../features/notifications/fixtures";
import NotificationsSettingsWrapper from "./NotificationsSettingsWrapper";

vi.mock("../../features/notifications/api");
vi.mock("../../features/auth/AuthContext", () => ({ useAuth: () => ({ me: null, logout: vi.fn() }), useOptionalAuth: () => ({ me: null, logout: vi.fn() }) }));
beforeEach(() => {
  vi.mocked(api.getPreferences).mockResolvedValue(structuredClone(fxSettings));
  vi.mocked(api.getReminderSettings).mockResolvedValue(structuredClone(fxReminderMembers));
});
it("places live notification settings inside the Profile frame with Settings selected", async () => {
  renderInShell(<NotificationsSettingsWrapper />, { path: "/profile/settings/notifications" });
  expect(screen.getByRole("heading", { level: 1, name: "Profile" })).toBeInTheDocument();
  const nav = screen.getByRole("navigation", { name: "Profile sections" });
  expect(within(nav).getByRole("link", { name: "Settings" }).closest("li")).toHaveAttribute("aria-current", "page");
  const content = within(screen.getByTestId("profile-content"));
  expect(await content.findByTestId("mf-nt-settings-row-monthly_reminder")).toBeInTheDocument();
  expect(content.getByRole("heading", { name: "Notifications" })).toBeInTheDocument();
  expect(screen.queryByText(/Today Unifolio only emails you the code/)).not.toBeInTheDocument();
});
