import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatGrams, formatRupees } from "../../lib/format";
import { goldCopy as copy } from "./goldCopy";
import physical from "./fixtures/gold_holding_physical.json";
import rough from "./fixtures/gold_rough_prompt.json";
import locker from "./fixtures/gold_locker_rows.json";
import { PhysicalGoldStep } from "./PhysicalGoldStep";
import { RoughEntryPrompt } from "./RoughEntryPrompt";
import { LockerList } from "./LockerList";

afterEach(cleanup);

const members = [
  { id: "00000000-0000-0000-0000-000000000065", name: "Mr X" },
  { id: "00000000-0000-0000-0000-000000000066", name: "Mrs X" },
];

it('physical step shows purity list and the three "how do you know the cost" options (V2)', () => {
  const value = { ...locker.pieces[0], name: physical.holding.name, gross_weight_g: physical.gross_weight_g };
  const onChange = vi.fn();
  render(<PhysicalGoldStep value={value} members={members} preview={physical} onChange={onChange} />);
  for (const name of ["Necklace", "Chain", "Bangles", "Ring", "Earrings", "Mangalsutra", "Coin", "Bar", "Other"]) expect(screen.getByRole("button", { name })).toBeInTheDocument();
  for (const name of ["24K", "22K", "18K", "14K"]) expect(screen.getByRole("button", { name })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "22K" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByLabelText(/Gold weight/)).toHaveValue(physical.gross_weight_g);
  for (const name of ["I know what I paid", "Estimate it for me", "Gift or inheritance"]) expect(screen.getByRole("button", { name })).toBeInTheDocument();
  expect(screen.getByTestId("gd-physical-fine-grams")).toHaveTextContent(formatGrams(physical.holding.fine_grams));
  expect(screen.getByTestId("gd-physical-value")).toHaveTextContent(formatRupees(physical.holding.value));
  for (const [label, kind] of [["I know what I paid", "purchase"], ["Estimate it for me", "estimated_from_rate"], ["Gift or inheritance", "gift_or_inheritance"]]) {
    fireEvent.click(screen.getByRole("button", { name: label }));
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ cost_basis_kind: kind }));
  }
  fireEvent.click(screen.getByRole("button", { name: "18K" }));
  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ purity_code: "18k" }));
});

it("PhysicalGoldStep_date_field_opens_calendar_and_blocks_typing", () => {
  const value = { ...locker.pieces[0], name: physical.holding.name, gross_weight_g: physical.gross_weight_g, cost_basis_kind: "purchase", acquired_on: "2026-09-01" };
  const onChange = vi.fn();
  const { container } = render(<PhysicalGoldStep value={value} members={members} preview={physical} onChange={onChange} />);
  expect(container.querySelector('input[type="date"]')).toBeNull();
  const input = screen.getByTestId("qf-date-input");
  fireEvent.change(input, { target: { value: "2026-01-01" } });
  expect(onChange).not.toHaveBeenCalled();

  fireEvent.click(input);
  const dialog = screen.getByRole("dialog", { name: "Choose date" });
  fireEvent.click(within(dialog).getByRole("button", { name: /^15 / }));
  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ acquired_on: "2026-09-15", acquired_on_precision: "day" }));
});

it('rough-entry prompt asks "Is this part of your rough entry of about 175 g?" with Yes default (W2)', () => {
  const onAnswer = vi.fn();
  const remainingHundredths = (BigInt(rough.fine_grams) * 100n - BigInt(physical.holding.fine_grams.replace(".", ""))).toString();
  const remainingFineGrams = remainingHundredths.slice(0, -2) + "." + remainingHundredths.slice(-2);
  const props = { prompt: rough, fineGramsAdded: physical.holding.fine_grams, remainingFineGrams, onAnswer };
  const view = render(<RoughEntryPrompt {...props} />);
  expect(screen.getByText(copy.todoCopy.roughPrompt.replace("{grams}", rough.fine_grams))).toBeInTheDocument();
  const yes = screen.getByRole("button", { name: /Yes, take it out of the rough entry/ });
  expect(yes).toHaveAttribute("aria-pressed", "true");
  expect(yes).toHaveTextContent(formatGrams(props.remainingFineGrams));
  expect(screen.getByTestId("gd-rough-reduction")).toHaveTextContent(formatGrams(physical.holding.fine_grams));
  fireEvent.click(yes);
  expect(onAnswer).toHaveBeenLastCalledWith(true);
  fireEvent.click(screen.getByRole("button", { name: copy.todoCopy.extraGold }));
  expect(onAnswer).toHaveBeenLastCalledWith(false);
  view.rerender(<RoughEntryPrompt {...props} value={false} />);
  expect(screen.getByRole("button", { name: copy.todoCopy.extraGold })).toHaveAttribute("aria-pressed", "true");
  expect(yes).toHaveAttribute("aria-pressed", "false");
});

it("locker list saves many pieces (V3)", () => {
  const onSave = vi.fn();
  render(<LockerList pieces={locker.pieces} members={members} values={locker.values} totals={{ gross_grams: locker.gross_grams, value: locker.total_value }} onChange={vi.fn()} onSave={onSave} onCancel={vi.fn()} />);
  const table = screen.getByRole("table");
  for (const name of ["Piece", "Owner", "Grams", "Purity", "Cost", "Value today"]) expect(within(table).getByRole("columnheader", { name })).toBeInTheDocument();
  const rows = within(table).getAllByTestId("gd-locker-piece");
  expect(rows).toHaveLength(4);
  locker.pieces.forEach((piece, index) => {
    expect(within(rows[index]).getByDisplayValue(piece.name)).toBeInTheDocument();
    expect(within(rows[index]).getByDisplayValue(piece.gross_weight_g)).toBeInTheDocument();
    expect(rows[index]).toHaveTextContent(formatRupees(locker.values[index]));
  });
  expect(rows[3]).toHaveTextContent("Add later");
  expect(screen.getByTestId("gd-locker-total")).toHaveTextContent(formatGrams(locker.gross_grams));
  expect(screen.getByTestId("gd-locker-total")).toHaveTextContent(formatRupees(locker.total_value));
  fireEvent.click(screen.getByRole("button", { name: "Save 4 pieces" }));
  expect(onSave).toHaveBeenCalledOnce();
  expect(onSave).toHaveBeenCalledWith(locker.pieces);
  expect(onSave.mock.calls[0][0][3]).toEqual(expect.objectContaining({ cost_basis_kind: "unknown", amount: null }));
});
