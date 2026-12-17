import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { ImportProvider } from "@/shell/nav/ImportProvider";
import { TestScopeProvider } from "@/shell/testing";
import { BlockedUnits } from "./BlockedUnits";

vi.mock("@/features/auth/AuthContext", () => ({ useAuth: () => ({ me: { user_id: "u-1" } }), useOptionalAuth: () => ({ me: { user_id: "u-1" } }) }));
import { blockedUnits } from "../fixtures/whatIfFixtures";

afterEach(cleanup);

it("03/5 explains all three blocked reasons and links to full-history upload", () => {
  render(
    <MemoryRouter>
      <TestScopeProvider>
        <BlockedUnits blocked={blockedUnits.response.blocked} />
      </TestScopeProvider>
    </MemoryRouter>,
  );
  expect(screen.getAllByTestId("mf-wi-blocked-row")).toHaveLength(3);
  for (const text of ["Lock-in till 14 Mar 2027", "Purchase date unknown", "Pledged (lien)", "3-year ELSS lock-in, per instalment", "Shown only when MF Central data has it"]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Upload a full-history statement" })).toHaveAttribute("href");
});

it("blocked_units_import_opens_member_chooser", () => {
  render(
    <MemoryRouter initialEntries={["/portfolio/mutual-funds/what-if"]}>
      <TestScopeProvider scope={{ viewMode: "aggregate", memberId: null, members: [{ id: "a", name: "Alice" }, { id: "b", name: "Bob" }] }}>
        <ImportProvider>
          <BlockedUnits blocked={blockedUnits.response.blocked} />
        </ImportProvider>
      </TestScopeProvider>
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByRole("link", { name: "Upload a full-history statement" }));
  expect(screen.getByRole("dialog", { name: "Whose data are you adding?" })).toBeInTheDocument();
});
