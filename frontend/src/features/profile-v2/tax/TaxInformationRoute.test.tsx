import { screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import route from "@/shell/routes/profile-tax.route";
import * as api from "./taxInfoApi";
import { taxInfoSharma } from "./taxInfoFixtures";

vi.mock("./taxInfoApi", () => ({ fetchTaxProfiles: vi.fn(), saveTaxProfile: vi.fn() }));
vi.mock("@/features/auth/AuthContext", () => ({ useAuth: () => ({ me: null, logout: vi.fn() }), useOptionalAuth: () => ({ me: null, logout: vi.fn() }) }));
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.fetchTaxProfiles).mockResolvedValue(structuredClone(taxInfoSharma));
});

async function routedPage() {
  const loaded = await route.page!();
  return loaded.default;
}

it("/profile/tax routes to the built Tax Information page inside the Profile frame, not the coming-soon page", async () => {
  const Page = await routedPage();
  renderInShell(<Page />, { path: "/profile/tax" });
  expect(screen.getByRole("heading", { level: 1, name: "Profile" })).toBeInTheDocument();
  const content = within(screen.getByTestId("profile-content"));
  expect(await content.findAllByTestId("mf-ti-member-row")).toHaveLength(3);
  expect(screen.queryByText(/coming/i)).not.toBeInTheDocument();
});

it("?member=<id> (Tax & Gains slab-missing link) preselects that member's row and focuses it", async () => {
  const Page = await routedPage();
  const asha = taxInfoSharma.members[2].member_id;
  renderInShell(<Page />, { path: `/profile/tax?member=${asha}` });
  const rows = await screen.findAllByTestId("mf-ti-member-row");
  expect(rows[2]).toHaveAttribute("aria-current", "true");
  expect(rows[0]).not.toHaveAttribute("aria-current");
  await waitFor(() => expect(rows[2].contains(document.activeElement)).toBe(true));
});

it("without ?member nothing is preselected and focus is left alone", async () => {
  const Page = await routedPage();
  renderInShell(<Page />, { path: "/profile/tax" });
  const rows = await screen.findAllByTestId("mf-ti-member-row");
  for (const row of rows) expect(row).not.toHaveAttribute("aria-current");
  expect(rows.some(row => row.contains(document.activeElement))).toBe(false);
});
