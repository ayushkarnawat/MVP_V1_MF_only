import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import * as scopeCtx from "../../shell/scope/ScopeContext";
import * as assetHooks from "../assets-shared/hooks";
import estimatePreview from "./fixtures/re_estimate_preview.json";
import pinLookup from "./fixtures/re_pin_lookup.json";
import valuation from "./fixtures/re_property_valuation.json";
import AddPropertyRoute from "./AddPropertyRoute";
import { CostValueStep } from "./CostValueStep";
import { PropertyBasicsStep } from "./PropertyBasicsStep";
import * as reHooks from "./hooks";

const baseCostValue = {
  type: "flat" as const,
  pin: "411045",
  purchase_price: "8000000",
  purchase_month: "2026-11",
  purchase_date: "2026-11-02",
  locality: "Baner",
  area: "1200",
  area_unit: "sq_ft" as const,
  valuation: {
    value: valuation.property.current_value,
    as_of: valuation.property.as_of,
    source: "self" as const,
  },
};

describe("Add property A2-5", () => {
  it("single_pin_office_fills_locality_and_stays_editable", () => {
    const onChange = vi.fn();
    const singleOfficeLookup = {
      ...pinLookup,
      district: "New Delhi",
      state_code: "DL",
      offices: [{ office_name: "Connaught Place", office_type: "PO" }],
    };

    const { rerender } = render(
      <PropertyBasicsStep
        value={{ type: "flat", pin: "110001", locality: "" }}
        pinLookup={singleOfficeLookup}
        onChange={onChange}
      />
    );
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({ locality: "Connaught Place" })
    );

    rerender(
      <PropertyBasicsStep
        value={{ type: "flat", pin: "110001", locality: "Connaught Place" }}
        pinLookup={singleOfficeLookup}
        onChange={onChange}
      />
    );
    const input = screen.getByLabelText(/Locality/);
    expect(input).toHaveValue("Connaught Place");
    expect(screen.getByTestId("qf-locality-auto-badge")).toHaveTextContent("auto");
    fireEvent.change(input, { target: { value: "Connaught Circus" } });
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({ locality: "Connaught Circus" })
    );
  });

  it("several_offices_show_chips", () => {
    render(
      <PropertyBasicsStep
        value={{ type: "flat", pin: "411045", locality: "" }}
        pinLookup={pinLookup}
        onChange={vi.fn()}
      />
    );
    for (const office of pinLookup.offices) {
      expect(screen.getByRole("button", { name: office.office_name })).toBeInTheDocument();
    }
  });

  it("date_field_has_calendar_and_rejects_typed_text", () => {
    const onChange = vi.fn();
    render(
      <CostValueStep
        value={baseCostValue}
        investedCost="8000000"
        estimatePreview={estimatePreview}
        stampDutyEstimate="560000"
        onChange={onChange}
      />
    );
    const input = screen.getByTestId("qf-date-input");
    expect(input).toHaveAttribute("readonly");
    expect(input).toHaveValue("02/11/2026");

    fireEvent.keyDown(input, { key: "a" });
    expect(onChange).not.toHaveBeenCalled();

    fireEvent.click(screen.getByTestId("qf-date-calendar-btn"));
    expect(screen.getByTestId("qf-date-calendar")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "15 November 2026" }));
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({ purchase_date: "2026-11-15" })
    );
  });

  it("stamp_duty_hint_when_buyer_kind_missing", () => {
    render(
      <CostValueStep
        value={{ ...baseCostValue, buyer_kind: undefined }}
        investedCost="8000000"
        estimatePreview={estimatePreview}
        stampDutyEstimate="560000"
        onChange={vi.fn()}
      />
    );
    expect(
      screen.getByText("choose buyer kind to fill stamp duty")
    ).toBeInTheDocument();
  });

  it("delhi_shows_no_rules_card", () => {
    render(
      <CostValueStep
        value={baseCostValue}
        investedCost="8000000"
        estimatePreview={{ estimate: null }}
        stampDutyEstimate={null}
        stateName="Delhi"
        onChange={vi.fn()}
      />
    );
    expect(screen.getByTestId("qf-stamp-duty-delhi-card")).toHaveTextContent(
      "Delhi circle rates are not loaded; enter yours"
    );
  });

  it("purchase_date_sent_to_stamp_duty", () => {
    const scopeSpy = vi.spyOn(scopeCtx, "useScope").mockReturnValue({
      viewMode: "aggregate",
      memberId: null,
      selectedMember: null,
      scopeKey: "aggregate",
      userId: "u1",
      flags: { real_estate: true },
      members: [{ id: "m1", name: "Asha Rao" }],
      setAggregate: vi.fn(),
      setMember: vi.fn(),
    } as unknown as ReturnType<typeof scopeCtx.useScope>);
    const consentSpy = vi.spyOn(assetHooks, "useAssetConsent").mockReturnValue({
      status: "ready",
      data: {
        document_type: "asset_tracking",
        document_version: "1",
        content: "",
        accepted: true,
      },
      error: null,
      retry: vi.fn(),
    });
    const stampDutySpy = vi
      .spyOn(reHooks, "useStampDuty")
      .mockReturnValue({ status: "empty", data: null, error: null, retry: vi.fn() });
    const pinSpy = vi.spyOn(reHooks, "usePinInfo").mockReturnValue({
      status: "ready",
      data: { ...pinLookup, state_code: "MH" },
      error: null,
      retry: vi.fn(),
    });
    const estSpy = vi.spyOn(reHooks, "useRealEstateEstimate").mockReturnValue({
      status: "ready",
      data: estimatePreview,
      error: null,
      retry: vi.fn(),
    });

    render(
      <MemoryRouter>
        <AddPropertyRoute />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: "Flat" }));
    fireEvent.change(screen.getByLabelText(/PIN code/), { target: { value: "411045" } });
    fireEvent.change(screen.getByLabelText(/Purchase price/), { target: { value: "8000000" } });
    fireEvent.change(screen.getByLabelText(/Bought in/), { target: { value: "2021-06" } });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.click(screen.getByTestId("qf-date-calendar-btn"));
    // The calendar opens on the current month; walk back to June 2021 (as a user would).
    for (let guard = 0; guard < 240 && !screen.queryByRole("button", { name: "2 June 2021" }); guard += 1) {
      fireEvent.click(screen.getByRole("button", { name: "Previous month" }));
    }
    fireEvent.click(screen.getByRole("button", { name: "2 June 2021" }));
    fireEvent.change(screen.getByLabelText("Buyer kind"), { target: { value: "male" } });
    fireEvent.change(screen.getByLabelText("Area kind"), { target: { value: "urban" } });

    expect(stampDutySpy).toHaveBeenCalledWith(
      expect.objectContaining({ on: "2021-06-02" })
    );

    scopeSpy.mockRestore();
    consentSpy.mockRestore();
    stampDutySpy.mockRestore();
    pinSpy.mockRestore();
    estSpy.mockRestore();
  });
});
