import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../lib/apiClient";
import * as miraApi from "../miraApi";
import { MonthView } from "../sheets/MonthView";
import { OrderCheck } from "../sheets/OrderCheck";
import type { WideSheet } from "../types";
import { CheckTable } from "./CheckTable";
import { PictureReader } from "./PictureReader";
import { buildOcrOptions, extractLines, maskSensitiveDigits, normalizeIndianDigits } from "./readWorker";

beforeEach(() => {
  vi.restoreAllMocks();
});

describe("Packet F8: Pictures, CheckTable, OrderCheck, MonthView", () => {
  it("passes only self-hosted URLs to PaddleOCR", () => {
    const opts = buildOcrOptions("https://app.unifolio.in");
    expect(opts.textDetectionModelAsset.url).toBe("https://app.unifolio.in/mira-reader/det.tar");
    expect(opts.textRecognitionModelAsset.url).toBe("https://app.unifolio.in/mira-reader/rec.tar");
    expect(opts.ortOptions.wasmPaths).toBe("https://app.unifolio.in/mira-reader/ort/");
  });

  it("uses the one reader that knows the rupee sign, for both languages", () => {
    expect(buildOcrOptions("").textRecognitionModelName).toBe("devanagari_PP-OCRv5_mobile_rec");
  });

  it("changes Hindi digits before masking, so an account number in them is hidden too", () => {
    const lines = extractLines([
      { text: "खाता १२३४५६७८९०१२", score: 0.9, poly: [] },
      { text: "₹४,82,300", score: 0.9, poly: [] },
      { text: "  ", score: 0.9, poly: [] },
    ]);
    expect(lines.map(line => line.text)).toEqual([expect.not.stringMatching(/[0-9०-९]/), "₹4,82,300"]);
  });

  it("card and PAN digits are masked before sending, while dates, folios, phones and amounts stay", () => {
    const masked = maskSensitiveDigits(
      "PAN ABCDE1234F Card 4111 2222 3333 4445 Acct 123456789012 Date 12 05 2023 14 06 2024 Folio 987654321098 Phone 9876543210 Amt ₹1,42,000",
    );
    expect(masked).not.toContain("ABCDE1234F");
    expect(masked).not.toContain("4111");
    expect(masked).not.toContain("123456789012");
    expect(masked).toContain("12 05 2023 14 06 2024");
    expect(masked).toContain("987654321098");
    expect(masked).toContain("9876543210");
    expect(masked).toContain("₹1,42,000");

    const prevLineMasked = extractLines([
      { text: "Account number", score: 0.9, poly: [] },
      { text: "123456789012", score: 0.9, poly: [] },
    ]);
    expect(prevLineMasked[1].text).not.toContain("123456789012");
  });

  it("accepts and normalizes Hindi digits", () => {
    expect(normalizeIndianDigits("₹१,००,०००")).toBe("₹1,00,000");
    expect(normalizeIndianDigits("₹1,42,०००")).toBe("₹1,42,000");
  });

  it("no request holds the picture when read on device", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    vi.mock("./readWorker", async importOriginal => {
      const actual = await importOriginal<typeof import("./readWorker")>();
      return {
        ...actual,
        readPictureOnDevice: vi.fn().mockResolvedValue([{ text: "Alpha Flexi Cap ₹2,00,000" }]),
      };
    });

    const onLinesRead = vi.fn();
    render(<PictureReader onLinesRead={onLinesRead} />);

    const input = screen.getByLabelText("Add a picture") as HTMLInputElement;
    const file = new File(["img"], "order.png", { type: "image/png" });
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(onLinesRead).toHaveBeenCalledWith([{ text: "Alpha Flexi Cap ₹2,00,000" }], true));
    expect(screen.getByText("Read on this device")).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("yes is off while a cell is unclear", async () => {
    const onConfirmAll = vi.fn();
    render(
      <CheckTable
        head={["Fund", "Units", "Value"]}
        rows={[
          { label: "Orbit Flexi Cap, Direct", cells: ["412.306", "₹84,120"] },
          { label: "Sigma Index Fund, Direct", cells: ["88_.140", "₹52,900"], warn: true, open_cells: [{ cell: 0, field: "row_1_units" }] },
        ]}
        onConfirmAll={onConfirmAll}
      />,
    );

    const yesBtn = screen.getByRole("button", { name: "Yes" });
    expect(yesBtn).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: "88_.140" }));
    const input = screen.getByLabelText("Sigma Index Fund, Direct Units") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "881.140" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() => expect(yesBtn).not.toBeDisabled());
    fireEvent.click(yesBtn);
    expect(onConfirmAll).toHaveBeenCalledTimes(1);
  });

  it("correcting the fund checks again", async () => {
    const updatedSheet: WideSheet = {
      sheet: "order",
      id: "ord-2",
      title: "Before you press",
      subtitle: "Order screen from another app, read on this device",
      fields: [
        { key: "action", label: "Action", value: "Redeem", kind: "text", unsure: false },
        { key: "fund", label: "Fund", value: "Crest Mid Cap", kind: "text", unsure: false },
        { key: "amount", label: "Amount", value: "₹2,00,000", kind: "money", unsure: false },
      ],
      left: [],
      right: [{ type: "figure", value: "You would receive about ₹1,99,500", tone: "plain", plain: "₹1,99,500" }],
    };
    const spy = vi.spyOn(miraApi, "orderCheck").mockResolvedValue(updatedSheet);

    render(
      <OrderCheck
        liveVariant
        sheet={{
          ...updatedSheet,
          fields: [
            { key: "action", label: "Action", value: "Redeem", kind: "text", unsure: false },
            { key: "fund", label: "Fund", value: "Alpha Flexi Cap", kind: "text", unsure: false },
            { key: "amount", label: "Amount", value: "₹2,00,000", kind: "money", unsure: false },
          ],
          right: [{ type: "figure", value: "You would receive about ₹1,98,867", tone: "plain", plain: "₹1,98,867" }],
        }}
        onClose={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Fund: Alpha Flexi Cap" }));
    const input = screen.getByLabelText("Fund");
    fireEvent.change(input, { target: { value: "Crest Mid Cap" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() =>
      expect(spy).toHaveBeenCalledWith(
        { fields: { action: "Redeem", fund: "Crest Mid Cap", amount: "₹2,00,000" } },
        expect.any(AbortSignal),
      ),
    );
    expect(await screen.findByText("You would receive about ₹1,99,500")).toBeInTheDocument();
  });

  it("a month without payments", async () => {
    const emptySheet: WideSheet = {
      sheet: "month",
      id: "2027-02",
      title: "What leaves in February",
      subtitle: "The whole family",
      left: [{ type: "figure", value: "₹0", tone: "plain", caption: "0 payments", plain: "₹0" }],
      right: [{ type: "rows", style: "checks", rows: [], plain: "No payments" }],
    };
    vi.spyOn(miraApi, "getOutgoings").mockResolvedValue(emptySheet);

    render(
      <MonthView
        sheet={{
          sheet: "month",
          id: "2027-01",
          title: "What leaves in January",
          subtitle: "The whole family",
          left: [{ type: "figure", value: "₹1,04,400", tone: "plain", caption: "across 6 payments", plain: "₹1,04,400" }],
          right: [{ type: "rows", style: "checks", rows: [{ label: "5 Jan: ₹65,300", mark: "ok", mark_text: "3" }], plain: "Payments" }],
        }}
        onClose={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Next month" }));
    expect(await screen.findByText("No payments in this month.")).toBeInTheDocument();
  });

  it("restores old fields and shows server sentence after a failed order check, and Escape closes only the open field", async () => {
    vi.spyOn(miraApi, "orderCheck").mockRejectedValue(
      new ApiError(500, { code: "error", message: "Could not check order right now." }),
    );
    const onClose = vi.fn();

    render(
      <OrderCheck
        liveVariant
        sheet={{
          sheet: "order",
          id: "ord-err",
          title: "Before you press",
          subtitle: "Order screen from another app, read on this device",
          fields: [
            { key: "action", label: "Action", value: "Redeem", kind: "text", unsure: false },
            { key: "fund", label: "Fund", value: "Alpha Flexi Cap", kind: "text", unsure: false },
          ],
          left: [],
          right: [{ type: "figure", value: "You would receive about ₹1,98,867", tone: "plain", plain: "₹1,98,867" }],
        }}
        onClose={onClose}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Fund: Alpha Flexi Cap" }));
    const input = screen.getByLabelText("Fund");
    fireEvent.keyDown(input, { key: "Escape" });
    expect(onClose).not.toHaveBeenCalled();
    expect(screen.queryByLabelText("Fund")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Fund: Alpha Flexi Cap" }));
    const input2 = screen.getByLabelText("Fund");
    fireEvent.change(input2, { target: { value: "Bad Fund" } });
    fireEvent.submit(input2.closest("form")!);

    expect(await screen.findByText("Could not check order right now.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Fund: Alpha Flexi Cap" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Fund: Bad Fund" })).toBeNull();
  });

  it("numbers glued to a word, American Express and grouped account numbers are masked too", () => {
    expect(maskSensitiveDigits("PANABCDE1234F")).toBe("PAN••••••••••");
    expect(maskSensitiveDigits("CardNo4111111111111111")).not.toMatch(/\d/);
    expect(maskSensitiveDigits("3782 822463 10005")).not.toMatch(/\d/);
    expect(maskSensitiveDigits("A/cNo123456789012")).not.toMatch(/\d/);
    expect(maskSensitiveDigits("A/c 1234 5678 9012")).not.toMatch(/\d/);
    expect(maskSensitiveDigits("A/c statement 01-12-2026 5,000")).toBe("A/c statement 01-12-2026 5,000");
  });
});
