import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import fourFixture from "../fixtures/variants_four.json";
import directOnlyFixture from "../fixtures/variants_direct_only.json";
import nullPlanFixture from "../fixtures/variants_null_plan.json";
import bonusFixture from "../fixtures/variants_bonus.json";
import type { Variant } from "./VariantSwitch.props";
import { VariantSwitch } from "./VariantSwitch";

const four = fourFixture as Variant[];
const directOnly = directOnlyFixture as Variant[];
const nullPlan = nullPlanFixture as Variant[];
const bonus = bonusFixture as Variant[];
const directGrowth = "00000000-0000-0000-0000-0000000000a1";
const regularGrowth = "00000000-0000-0000-0000-0000000000a2";
const directPayout = "00000000-0000-0000-0000-0000000000a3";
const directReinvest = "00000000-0000-0000-0000-0000000000a4";

it("explains why the other option has no rank", () => {
  const variants: Variant[] = [{ ...four[0], option: "other" }];
  render(<VariantSwitch variants={variants} current={variants[0].scheme_id} onSelect={vi.fn()} />);
  expect(screen.getByTestId("ex-variant-unranked-note").textContent).toBe(copy.variant.otherUnranked);
});

it("shows four variants in fixed plan and option order and selects sibling ids", () => {
  const onSelect = vi.fn();
  render(<VariantSwitch variants={four} current={directGrowth} onSelect={onSelect} />);
  const card = screen.getByTestId("ex-variant-switch");
  expect(within(card).getByRole("heading", { name: copy.variant.title })).toBeInTheDocument();
  expect(within(card).getByText(copy.variant.count.replace("{count}", "4"), { exact: true })).toBeInTheDocument();
  const plan = within(card).getByRole("radiogroup", { name: copy.variant.plan });
  expect(plan).toBe(screen.getByTestId("ex-variant-plan"));
  const direct = within(plan).getByRole("radio", { name: copy.variant.direct });
  const regular = within(plan).getByRole("radio", { name: copy.variant.regular });
  expect(within(plan).getAllByRole("radio")).toEqual([direct, regular]);
  expect(direct).toBeChecked();
  expect(regular).not.toBeChecked();
  const option = within(card).getByRole("radiogroup", { name: copy.variant.option });
  expect(option).toBe(screen.getByTestId("ex-variant-option"));
  const growth = within(option).getByRole("radio", { name: copy.variant.growth });
  const payout = within(option).getByRole("radio", { name: copy.variant.idcwPayout });
  const reinvest = within(option).getByRole("radio", { name: copy.variant.idcwReinvest });
  expect(within(option).getAllByRole("radio")).toEqual([growth, payout, reinvest]);
  expect(growth).toBeChecked();
  expect(payout).not.toBeChecked();
  expect(reinvest).not.toBeChecked();
  expect(card).not.toHaveTextContent(/cheaper/i);
  expect(card).not.toHaveTextContent(/better/i);
  expect(screen.queryByTestId("ex-variant-unranked-note")).not.toBeInTheDocument();
  fireEvent.click(regular);
  expect(onSelect).toHaveBeenCalledExactlyOnceWith(regularGrowth);
  fireEvent.click(payout);
  expect(onSelect.mock.calls).toEqual([[regularGrowth], [directPayout]]);
  fireEvent.click(reinvest);
  expect(onSelect.mock.calls).toEqual([[regularGrowth], [directPayout], [directReinvest]]);
});

it("disables the only plan while keeping both options available and no held note", () => {
  const onSelect = vi.fn();
  render(<VariantSwitch variants={directOnly} current="00000000-0000-0000-0000-0000000000b1" onSelect={onSelect} />);
  const plan = screen.getByRole("radiogroup", { name: copy.variant.plan });
  expect(plan).toBe(screen.getByTestId("ex-variant-plan"));
  expect(plan).toHaveAttribute("aria-disabled", "true");
  const direct = within(plan).getByRole("radio", { name: copy.variant.direct });
  expect(within(plan).getAllByRole("radio")).toEqual([direct]);
  expect(direct).toBeChecked();
  expect(screen.queryByRole("radio", { name: copy.variant.regular })).not.toBeInTheDocument();
  fireEvent.click(direct);
  expect(onSelect).not.toHaveBeenCalled();
  const option = screen.getByRole("radiogroup", { name: copy.variant.option });
  expect(option).toBe(screen.getByTestId("ex-variant-option"));
  expect(option).not.toHaveAttribute("aria-disabled", "true");
  expect(within(option).getAllByRole("radio")).toEqual([
    within(option).getByRole("radio", { name: copy.variant.growth }),
    within(option).getByRole("radio", { name: copy.variant.idcwPayout }),
  ]);
  expect(screen.queryByTestId("ex-variant-held-note")).not.toBeInTheDocument();
});

it("names the held variant's Regular or Direct plan", () => {
  const onSelect = vi.fn();
  const { rerender } = render(<VariantSwitch variants={four} current={directGrowth} onSelect={onSelect} />);
  expect(screen.getByTestId("ex-variant-held-note")).toHaveTextContent(copy.variant.held.replace("{plan}", copy.variant.regular));
  rerender(<VariantSwitch variants={four.map(variant => ({ ...variant, held: variant.scheme_id === directGrowth }))} current={directGrowth} onSelect={onSelect} />);
  expect(screen.getByTestId("ex-variant-held-note")).toHaveTextContent(copy.variant.held.replace("{plan}", copy.variant.direct));
});

it("shows the unranked note when IDCW payout is selected", () => {
  render(<VariantSwitch variants={four} current={directPayout} onSelect={vi.fn()} />);
  expect(screen.getByTestId("ex-variant-unranked-note")).toBeInTheDocument();
  expect(screen.getByTestId("ex-variant-unranked-note").textContent).toBe(copy.variant.unranked);
  expect(within(screen.getByRole("radiogroup", { name: copy.variant.option })).getByRole("radio", { name: copy.variant.idcwPayout })).toBeChecked();
  expect(within(screen.getByRole("radiogroup", { name: copy.variant.plan })).getByRole("radio", { name: copy.variant.direct })).toBeChecked();
});

it("never guesses an unknown plan (packet section 5)", () => {
  const onSelect = vi.fn();
  const { rerender } = render(<VariantSwitch variants={nullPlan} current="00000000-0000-0000-0000-0000000000c3" onSelect={onSelect} />);
  const plan = screen.getByRole("radiogroup", { name: copy.variant.plan });
  expect(plan).toBe(screen.getByTestId("ex-variant-plan"));
  const direct = within(plan).getByRole("radio", { name: copy.variant.direct });
  const regular = within(plan).getByRole("radio", { name: copy.variant.regular });
  expect(within(plan).getAllByRole("radio")).toEqual([direct, regular]);
  expect(direct).not.toBeChecked();
  expect(regular).not.toBeChecked();
  expect(within(screen.getByRole("radiogroup", { name: copy.variant.option })).getByRole("radio", { name: copy.variant.idcwPayout })).toBeChecked();
  expect(screen.queryByTestId("ex-variant-held-note")).not.toBeInTheDocument();
  rerender(<VariantSwitch variants={nullPlan} current="00000000-0000-0000-0000-0000000000c1" onSelect={onSelect} />);
  expect(within(screen.getByRole("radiogroup", { name: copy.variant.plan })).getByRole("radio", { name: copy.variant.direct })).toBeChecked();
});

it("shows bonus as unranked (packet section 6 text: payout and bonus options)", () => {
  render(<VariantSwitch variants={bonus} current="00000000-0000-0000-0000-0000000000d2" onSelect={vi.fn()} />);
  expect(within(screen.getByRole("radiogroup", { name: copy.variant.option })).getByRole("radio", { name: copy.variant.bonus })).toBeChecked();
  expect(screen.getByTestId("ex-variant-unranked-note").textContent).toBe(copy.variant.unranked);
});

it("renders nothing without a family (packet open point 2)", () => {
  const { container } = render(<VariantSwitch variants={[]} current={directGrowth} onSelect={vi.fn()} />);
  expect(container).toBeEmptyDOMElement();
  expect(screen.queryByTestId("ex-variant-switch")).not.toBeInTheDocument();
});

it("keeps only the checked radio in the tab order (roving tabindex)", () => {
  render(<VariantSwitch variants={four} current={directGrowth} onSelect={vi.fn()} />);
  const plan = screen.getByTestId("ex-variant-plan");
  expect(within(plan).getByRole("radio", { name: copy.variant.direct })).toHaveAttribute("tabindex", "0");
  expect(within(plan).getByRole("radio", { name: copy.variant.regular })).toHaveAttribute("tabindex", "-1");
  const option = screen.getByTestId("ex-variant-option");
  expect(within(option).getByRole("radio", { name: copy.variant.growth })).toHaveAttribute("tabindex", "0");
  expect(within(option).getByRole("radio", { name: copy.variant.idcwPayout })).toHaveAttribute("tabindex", "-1");
  expect(within(option).getByRole("radio", { name: copy.variant.idcwReinvest })).toHaveAttribute("tabindex", "-1");
});

it("puts the first radio in the tab order when none is checked (unknown plan)", () => {
  render(<VariantSwitch variants={nullPlan} current="00000000-0000-0000-0000-0000000000c3" onSelect={vi.fn()} />);
  const plan = screen.getByTestId("ex-variant-plan");
  expect(within(plan).getByRole("radio", { name: copy.variant.direct })).toHaveAttribute("tabindex", "0");
  expect(within(plan).getByRole("radio", { name: copy.variant.regular })).toHaveAttribute("tabindex", "-1");
});

it("moves focus to the newly selected radio after an arrow key", () => {
  const onSelect = vi.fn();
  render(<VariantSwitch variants={four} current={directGrowth} onSelect={onSelect} />);
  const plan = screen.getByTestId("ex-variant-plan");
  const direct = within(plan).getByRole("radio", { name: copy.variant.direct });
  const regular = within(plan).getByRole("radio", { name: copy.variant.regular });
  direct.focus();
  fireEvent.keyDown(direct, { key: "ArrowRight" });
  expect(onSelect).toHaveBeenCalledExactlyOnceWith(regularGrowth);
  expect(regular).toHaveFocus();
  const option = screen.getByTestId("ex-variant-option");
  const growth = within(option).getByRole("radio", { name: copy.variant.growth });
  const reinvest = within(option).getByRole("radio", { name: copy.variant.idcwReinvest });
  growth.focus();
  fireEvent.keyDown(growth, { key: "ArrowLeft" });
  expect(reinvest).toHaveFocus();
});

it("names every held plan when both Direct and Regular are held", () => {
  const bothHeld = four.map(variant => ({ ...variant, held: variant.scheme_id === directGrowth || variant.scheme_id === regularGrowth }));
  render(<VariantSwitch variants={bothHeld} current={directGrowth} onSelect={vi.fn()} />);
  const note = screen.getByTestId("ex-variant-held-note");
  expect(note).toHaveTextContent(copy.variant.held.replace("{plan}", copy.variant.direct));
  expect(note).toHaveTextContent(copy.variant.held.replace("{plan}", copy.variant.regular));
});

it("lets a null-plan page move to the family's only known plan", () => {
  const onSelect = vi.fn();
  const oneKnownPlan: Variant[] = [
    { scheme_id: "00000000-0000-0000-0000-0000000000e1", plan: "direct", option: "growth", held: false },
    { scheme_id: "00000000-0000-0000-0000-0000000000e2", plan: null, option: "idcw_payout", held: false },
  ];
  const { rerender } = render(<VariantSwitch variants={oneKnownPlan} current="00000000-0000-0000-0000-0000000000e2" onSelect={onSelect} />);
  const plan = screen.getByTestId("ex-variant-plan");
  expect(plan).not.toHaveAttribute("aria-disabled", "true");
  fireEvent.click(within(plan).getByRole("radio", { name: copy.variant.direct }));
  expect(onSelect).toHaveBeenCalledExactlyOnceWith("00000000-0000-0000-0000-0000000000e1");
  // From the Direct page there is nowhere to go, so the switch is disabled again.
  rerender(<VariantSwitch variants={oneKnownPlan} current="00000000-0000-0000-0000-0000000000e1" onSelect={onSelect} />);
  expect(screen.getByTestId("ex-variant-plan")).toHaveAttribute("aria-disabled", "true");
});

it("disables the plan switch for a single-variant family", () => {
  render(<VariantSwitch variants={[four[0]]} current={directGrowth} onSelect={vi.fn()} />);
  expect(screen.getByTestId("ex-variant-plan")).toHaveAttribute("aria-disabled", "true");
});

it("sizes the card heading with the same token as SectionUnavailable", () => {
  render(<VariantSwitch variants={four} current={directGrowth} onSelect={vi.fn()} />);
  expect(screen.getByRole("heading", { name: copy.variant.title })).toHaveStyle({ fontSize: "var(--type-h2-size)" });
});
