import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { x1 } from "./fixtures/x1";
import type { WideSheet } from "./types";
import { WideSheetView } from "./WideSheet";

describe("WideSheetView", () => {
  it("focus stays inside and returns", async () => {
    function Harness() {
      const [open, setOpen] = useState(false);
      return (
        <div>
          <button type="button" onClick={() => setOpen(true)}>
            Open second you
          </button>
          {open && <WideSheetView sheet={x1.sheet!} onClose={() => setOpen(false)} />}
        </div>
      );
    }

    render(<Harness />);
    const trigger = screen.getByRole("button", { name: "Open second you" });
    trigger.focus();
    fireEvent.click(trigger);

    const dialog = screen.getByRole("dialog", { name: "The you who did nothing" });
    expect(dialog).toBeInTheDocument();
    expect(dialog.contains(document.activeElement)).toBe(true);

    const closeBtn = screen.getByRole("button", { name: "Close" });
    fireEvent.click(closeBtn);

    expect(screen.queryByRole("dialog")).toBeNull();
    await waitFor(() => expect(trigger).toHaveFocus());
  });

  it("Esc closes only the sheet, not the panel behind it", () => {
    const onCloseSheet = vi.fn();
    const onOuterEscape = vi.fn();

    render(
      <div onKeyDown={e => e.key === "Escape" && !e.defaultPrevented && onOuterEscape()}>
        <WideSheetView sheet={x1.sheet!} onClose={onCloseSheet} />
      </div>,
    );

    const dialog = screen.getByRole("dialog", { name: "The you who did nothing" });
    fireEvent.keyDown(dialog, { key: "Escape" });

    expect(onCloseSheet).toHaveBeenCalledTimes(1);
    expect(onOuterEscape).not.toHaveBeenCalled();
  });

  it("renders fields, and sends all slider values once the moving stops", () => {
    vi.useFakeTimers();
    const onSlider = vi.fn();
    const sheetWithExtras: WideSheet = {
      ...x1.sheet!,
      fields: [
        { key: "folio", label: "Folio", value: "123456", kind: "text", unsure: false },
        { key: "date", label: "Date", value: "2026-12-01", kind: "date", unsure: true },
      ],
      sliders: [
        {
          key: "amount",
          label: "Monthly SIP",
          min: "5000",
          max: "50000",
          step: "1000",
          value: "15000",
          shown: "₹15,000",
        },
      ],
    };

    render(<WideSheetView sheet={sheetWithExtras} onSlider={onSlider} onClose={vi.fn()} />);

    expect(screen.getByText("Folio")).toBeInTheDocument();
    expect(screen.getByText("123456")).toBeInTheDocument();
    expect(screen.getByText("Date").closest("div")).toHaveClass("mira-w");

    const slider = screen.getByRole("slider", { name: "Monthly SIP" });
    fireEvent.change(slider, { target: { value: "20000" } });
    fireEvent.change(slider, { target: { value: "25000" } });
    expect(onSlider).not.toHaveBeenCalled();
    act(() => { vi.advanceTimersByTime(300); });
    expect(onSlider).toHaveBeenCalledTimes(1);
    expect(onSlider).toHaveBeenCalledWith({ amount: "25000" });
    vi.useRealTimers();
  });

  it("while a request runs nothing can be pressed twice, and an error leaves the sheet as it was", () => {
    const onDo = vi.fn();
    const { rerender } = render(<WideSheetView sheet={x1.sheet!} busy onDo={onDo} onClose={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: "Show all 14" }));
    expect(onDo).not.toHaveBeenCalled();
    rerender(<WideSheetView sheet={x1.sheet!} error="That did not work." onDo={onDo} onClose={vi.fn()} />);
    expect(screen.getByRole("alert")).toHaveTextContent("That did not work.");
    fireEvent.click(screen.getByRole("button", { name: "Show all 14" }));
    expect(onDo).toHaveBeenCalledTimes(1);
  });
});
