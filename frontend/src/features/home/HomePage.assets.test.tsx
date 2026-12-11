import { cleanup, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "../../shell/testing";
import { HomePage } from "./HomePage";
import allocation from "./fixtures/home_allocation_gre.json";
import { MEMBERS, mockHomeApi } from "./testing/homeApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("mounts share-of-wealth tiles from the Home allocation response below the wealth card", async () => {
  mockHomeApi({ allocation });
  renderInShell(<HomePage />, { scope: { members: MEMBERS } });
  const share = await screen.findByText("includes 1 rough entry");
  expect(screen.getByTestId("home-wealth").compareDocumentPosition(share) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
