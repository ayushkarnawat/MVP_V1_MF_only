import { act, render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { canMiraGo, findGoTarget } from "./path";
import { Pointer } from "./Pointer";

describe("Packet F10: Pointer and path", () => {
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("a missing card says where to look in words", () => {
    vi.useFakeTimers();
    const onMissing = vi.fn();
    render(<Pointer card="nonexistent-card" onMissing={onMissing} />);
    act(() => {
      vi.advanceTimersByTime(5200);
    });
    expect(onMissing).toHaveBeenCalledWith("nonexistent-card");
  });

  it('"go" never presses a submit button', () => {
    const submitBtn = document.createElement("button");
    submitBtn.type = "submit";
    expect(canMiraGo(submitBtn)).toBe(false);

    const noGoLink = document.createElement("a");
    noGoLink.href = "/save";
    noGoLink.setAttribute("data-mira-go", "no");
    expect(canMiraGo(noGoLink)).toBe(false);

    const safeLink = document.createElement("a");
    safeLink.href = "/portfolio/mutual-funds/tax-and-gains";
    expect(canMiraGo(safeLink)).toBe(true);

    const safeTab = document.createElement("button");
    safeTab.type = "button";
    safeTab.setAttribute("role", "tab");
    expect(canMiraGo(safeTab)).toBe(true);

    const containerWithSubmit = document.createElement("div");
    containerWithSubmit.appendChild(submitBtn);
    expect(findGoTarget(containerWithSubmit)).toBeNull();
  });

  it("reduced motion shows the outline at once", () => {
    vi.spyOn(window, "matchMedia").mockReturnValue({
      matches: true,
      media: "(prefers-reduced-motion: reduce)",
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    } as unknown as MediaQueryList);

    const el = document.createElement("div");
    el.setAttribute("data-mira-card", "mf-tax-working");
    el.getBoundingClientRect = () => ({
      left: 100,
      top: 200,
      width: 300,
      height: 150,
      right: 400,
      bottom: 350,
      x: 100,
      y: 200,
      toJSON: () => {},
    });
    document.body.appendChild(el);

    const { container } = render(<Pointer card="mf-tax-working" />);
    const lit = container.querySelector(".mira-lit");
    expect(lit).not.toBeNull();
    expect(container.querySelector(".mira-las")).toBeNull();
    expect(container.querySelector(".mira-ptr")).toBeNull();

    document.body.removeChild(el);
  });
});
