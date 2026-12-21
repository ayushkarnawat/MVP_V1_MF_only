import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import loan from "./fixtures/re_loan.json";
import rent from "./fixtures/re_rent.json";
import delhi from "./fixtures/re_rr_delhi.json";
import reminders from "./fixtures/re_reminders.json";
import { LoanPanel } from "./LoanPanel";
import { LoanSolveSheet } from "./LoanSolveSheet";
import { PropertyReminderCard } from "./PropertyReminderCard";
import { ReadyReckonerCard } from "./ReadyReckonerCard";
import { RemindersSettingsBlock } from "./RemindersSettingsBlock";
import { RentCheckCard } from "./RentCheckCard";

afterEach(cleanup);

it("LoanPanel shows EMIs paid and Ends rows (R8)", () => {
  render(
    <LoanPanel
      loans={[loan]}
      propertyValue="13500000"
      netValue="9000000"
      onAddLoan={vi.fn()}
      onUseEstimate={vi.fn()}
    />,
  );
  expect(screen.getByText("EMIs paid")).toBeInTheDocument();
  expect(screen.getByText("63 (Jul 2021 → Sep 2026)")).toBeInTheDocument();
  expect(screen.getByText("Ends")).toBeInTheDocument();
  expect(screen.getByText("Jun 2041 · 14 yrs 9 m left")).toBeInTheDocument();
});

it("LoanSolveSheet has modal title, accessible name, units, Start, and summary (V9)", () => {
  render(
    <LoanSolveSheet
      open
      propertyName="Flat · Baner"
      initialValue={{ amount: loan.amount, emi: loan.emi, rate: loan.rate, months: loan.months }}
      loan={loan}
      onSolve={vi.fn().mockResolvedValue({ amount: loan.amount, emi: loan.emi, rate: loan.rate, months: loan.months })}
      onSave={vi.fn()}
      onCancel={vi.fn()}
    />,
  );
  expect(screen.getByRole("dialog", { name: "Home loan · Flat · Baner" })).toBeInTheDocument();
  expect(screen.getByText("% a year")).toBeInTheDocument();
  expect(screen.getByText(/20 years/)).toBeInTheDocument();
  expect(screen.getByText("Start")).toBeInTheDocument();
  expect(screen.getByText(/After 63 EMIs:/)).toBeInTheDocument();
  expect(screen.getByText(/ends Jun 2041/)).toBeInTheDocument();
});

it("RentCheckCard shows 2-decimal yields (V10)", () => {
  render(
    <RentCheckCard
      propertyName="Flat · Baner"
      data={rent}
      onKeep={vi.fn()}
      onChanged={vi.fn()}
      onVacant={vi.fn()}
    />,
  );
  expect(screen.getByText(/4\.00%/)).toBeInTheDocument();
  expect(screen.getByText(/3\.41%/)).toBeInTheDocument();
});

it("ReadyReckonerCard shows 5 state links in typed mode and Use + Area in delhi mode (R10, W10)", () => {
  const view = render(
    <ReadyReckonerCard
      mode="typed"
      initialInputs={{ rate: "80000", unit: "sqm", area_basis: "built_up", year: 2026, zone_label: "Zone 4", area: "133.8" }}
      result={{ rr_source: "placeholder", value: "10702341", difference_percent: "26.14", label: "Reference" }}
      currentValue="13500000"
      onCalculate={vi.fn()}
      onUse={vi.fn()}
    />,
  );
  expect(screen.getByRole("link", { name: "Karnataka · Kaveri guidance value" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Tamil Nadu · TNREGINET" })).toBeInTheDocument();
  expect(screen.getByText("Other states")).toBeInTheDocument();
  view.unmount();

  render(
    <ReadyReckonerCard
      mode="delhi"
      pin="110017"
      category="D"
      categories={delhi.categories}
      result={delhi}
      currentValue="22500000"
      area="133.8"
      onCategoryChange={vi.fn()}
    />,
  );
  expect(screen.getByLabelText("Use", { exact: true })).toHaveValue("Residential");
  expect(screen.getByLabelText("Area on RR basis", { exact: true })).toHaveValue("133.8 sq m");
});

it("PropertyReminderCard bolds lead-in sentence and RemindersSettingsBlock right-aligns scope (W7)", () => {
  const view = render(
    <PropertyReminderCard
      data={reminders}
      onUpdateValue={vi.fn()}
      onKeep={vi.fn()}
      onSnooze={vi.fn()}
    />,
  );
  const msg = screen.getByTestId("re-reminder-message");
  expect(msg.querySelector("b")?.textContent).toBe("We are estimating this value from the NHB city index.");
  view.unmount();

  render(<RemindersSettingsBlock data={reminders} />);
  const scope = screen.getByText("for the whole family");
  expect(scope.closest("h6")).toHaveClass("justify-between");
});
