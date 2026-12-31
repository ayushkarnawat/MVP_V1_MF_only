import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../lib/apiClient";
import { j11 } from "../fixtures/j11";
import * as miraApi from "../miraApi";
import type { WideSheet } from "../types";
import { MonthView } from "./MonthView";

const LIVE_SHEET: WideSheet = {
  sheet: "month",
  id: "2027-02",
  title: "What leaves in February 2027",
  subtitle: "Rohan",
  left: [
    { type: "figure", value: "₹2,500", tone: "plain", caption: "across 1 payment", plain: "₹2,500 across 1 payment" },
    {
      type: "chart",
      chart: "month",
      plain: "February 2027",
      points: Array.from({ length: 28 }, (_, i) => ({
        x: String(i + 1),
        y: i === 9 ? "2500" : "0",
        y2: "0",
        tone: i === 9 ? "warn" : undefined,
        amount: i === 9 ? "2,500" : undefined,
      })),
    },
  ],
  right: [
    {
      type: "missing",
      title: "10 February is the heavy day",
      text: "₹2,500 · Rohan",
      plain: "10 February is the heavy day ₹2,500 · Rohan",
    },
    {
      type: "rows",
      style: "checks",
      plain: "Payments",
      rows: [
        {
          label: "10 February: ₹2,500",
          sub: "Rohan · Club fee ₹2,500",
          mark: "ok",
          mark_text: "1",
          actions: [
            {
              label: "Delete Club fee",
              do: { kind: "sheet", sheet: "month", id: "out-1" },
            },
          ],
        },
        {
          label: "I can't see cards, rent or your bank balance.",
          mark: "nn",
          mark_text: "–",
        },
      ],
    },
    {
      type: "next",
      style: "foot",
      plain: "a payment March 2027",
      items: [
        { label: "Add a payment", do: { kind: "focus" } },
        { label: "March 2027", do: { kind: "sheet", sheet: "month", id: "2027-03" } },
      ],
    },
  ],
};

describe("MonthView", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders gallery case j11 in staticMode with no delete buttons", () => {
    const { container } = render(
      <MonthView sheet={j11.sheet!} staticMode onClose={vi.fn()} />,
    );
    expect(container.querySelector("section.mira-ws.mira-nw")).not.toBeNull();
    expect(container.querySelector(".mira-calx")).not.toBeNull();
    expect(container.querySelectorAll(".mira-cl")).toHaveLength(5);
    expect(screen.queryByRole("button", { name: /Delete/i })).toBeNull();
  });

  it("sends label, stripped amount, frequency, clamped next_date, member_id and confirmed on add", async () => {
    const addSpy = vi.spyOn(miraApi, "addOutgoing").mockResolvedValue({
      ...LIVE_SHEET,
      left: [
        { type: "figure", value: "₹3,750", tone: "plain", caption: "across 2 payments", plain: "₹3,750" },
        LIVE_SHEET.left[1],
      ],
    });

    render(<MonthView sheet={LIVE_SHEET} memberId="m-1" onClose={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "Add a payment" }));

    const saveBtn = screen.getByRole("button", { name: "Yes" });
    expect(saveBtn).toBeDisabled();

    // Edit What
    fireEvent.click(screen.getByText("What"));
    fireEvent.change(screen.getByLabelText("What"), { target: { value: "LIC Premium" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    // Edit Amount with ₹ and comma
    fireEvent.click(screen.getByText("Amount"));
    fireEvent.change(screen.getByLabelText("Amount"), { target: { value: "₹1,250" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    // Edit Day of month = 31 (clamped to 2027-02-28)
    fireEvent.click(screen.getByText("Day of month"));
    fireEvent.change(screen.getByLabelText("Day of month"), { target: { value: "31" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    // Edit How often = annual
    fireEvent.click(screen.getByText("How often"));
    fireEvent.change(screen.getByLabelText("How often"), { target: { value: "annual" } });

    expect(saveBtn).not.toBeDisabled();
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(addSpy).toHaveBeenCalledWith(
        {
          label: "LIC Premium",
          amount: "1250",
          frequency: "annual",
          next_date: "2027-02-28",
          member_id: "m-1",
          confirmed: true,
        },
        "2027-02",
        "m-1",
      );
    });
  });

  it("prevents double-tap on delete, disables buttons while busy, and shows server error on failure", async () => {
    let rejectDelete!: (err: unknown) => void;
    const delSpy = vi.spyOn(miraApi, "deleteOutgoing").mockImplementation(
      () =>
        new Promise((_, reject) => {
          rejectDelete = reject;
        }),
    );

    render(<MonthView sheet={LIVE_SHEET} memberId="m-1" onClose={vi.fn()} />);

    const deleteBtn = screen.getByRole("button", { name: "Delete Club fee" });
    fireEvent.click(deleteBtn);
    fireEvent.click(deleteBtn);

    expect(delSpy).toHaveBeenCalledTimes(1);
    expect(delSpy).toHaveBeenCalledWith("out-1", "2027-02", "m-1");
    expect(screen.getByRole("button", { name: "Add a payment" })).toBeDisabled();

    rejectDelete(new ApiError(404, { code: "not_found", message: "I couldn't find that." }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("I couldn't find that.");
    });
    expect(screen.getByText("10 February: ₹2,500")).toBeInTheDocument();
  });
});
