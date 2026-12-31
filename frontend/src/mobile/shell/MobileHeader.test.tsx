import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MobileHeader } from "./MobileHeader";

const miraState = vi.hoisted(() => ({ enabled: false }));

vi.mock("@/shell", () => ({
  useMira: () => ({
    openMira: vi.fn(),
    isOpen: false,
    status: miraState.enabled ? { enabled: true } : { enabled: false },
  }),
}));

describe("MobileHeader Ask Mira flag gate", () => {
  it("14: hides Ask Mira when Mira flag is off and shows it when enabled", () => {
    miraState.enabled = false;
    const { rerender } = render(<MobileHeader />);
    expect(screen.queryByRole("button", { name: "Ask Mira" })).toBeNull();

    miraState.enabled = true;
    rerender(<MobileHeader />);
    expect(screen.getByRole("button", { name: "Ask Mira" })).toBeInTheDocument();
  });
});
