import { screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "../testing";
import { buildRegistry } from "../registry/buildRegistry";

// ShellRoutes now reads the gold and real-estate flags from the signed-in user (H-FE1a).
vi.mock("../../features/auth/AuthContext", () => ({ useAuth: () => ({ me: { user_id: "u-1", email: null, phone_number: null } }), useOptionalAuth: () => ({ me: { user_id: "u-1", email: null, phone_number: null } }) }));

// /portfolio went live with the Portfolio page (PF1), so the Investments link on a placeholder is a real link now.
it("shows the matched route title, Coming soon and the Investments link", async () => {
  renderInShell(undefined, { path: "/portfolio/others" });
  expect(await screen.findByRole("heading", { name: "Others" })).toBeInTheDocument();
  expect(screen.getByRole("main")).toHaveTextContent("Coming soon");
  expect(screen.getByRole("main").querySelector('a[href="/portfolio"]')).toHaveTextContent("Investments");
});

it("enables the Investments link using fixture registry status", async () => {
  const routes = buildRegistry().map(route => route.id === "portfolio" ? { ...route, status: "live" as const } : route);
  renderInShell(undefined, { path: "/portfolio/others", routes });
  await screen.findByRole("heading", { name: "Others" });
  expect(screen.getByRole("main").querySelector('a[href="/portfolio"]')).toHaveTextContent("Investments");
});
