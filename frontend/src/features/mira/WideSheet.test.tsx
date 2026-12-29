import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { x1 } from "./fixtures/x1";
import type { WideSheet } from "./types";
import { WideSheetView } from "./WideSheet";

describe("WideSheetView", () => {
  it("focus stays inside and returns", () => {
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
    expect(trigger).toHaveFocus();
  });

  it("Esc closes only the sheet", () => {
    const onCloseSheet = vi.fn();
    const onOuterEscape = vi.fn();

    render(
      <div onKeyDown={e => e.key === "Escape" && onOuterEscape()}>
        <WideSheetView sheet={x1.sheet!} onClose={onCloseSheet} />
      </div>,
    );

    const dialog = screen.getByRole("dialog", { name: "The you who did nothing" });
    fireEvent.keyDown(dialog, { key: "Escape" });

    expect(onCloseSheet).toHaveBeenCalledTimes(1);
    expect(onOuterEscape).not.toHaveBeenCalled();
  });

  it("renders fields and sliders for later sheets", () => {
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
    fireEvent.change(slider, { target: { value: "25000" } });
    expect(onSlider).toHaveBeenCalledWith("amount", "25000");
  });
});
