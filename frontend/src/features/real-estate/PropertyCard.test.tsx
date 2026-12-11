import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatCompactRupees, formatPercent } from "../../lib/format";
import variants from "./fixtures/re_card_variants.json";
import { PropertyCard } from "./PropertyCard";

afterEach(cleanup);

it("card variants under construction, vacant, plot (R13)", () => {
  for (const property of variants) {
    const onOpen = vi.fn();
    const onAddRent = vi.fn();
    const onUpdateValue = vi.fn();
    const view = render(<PropertyCard property={property} asOf="2026-09-30" onOpen={onOpen} onAddRent={onAddRent} onUpdateValue={onUpdateValue} />);
    const root = screen.getByTestId("re-property-card");
    expect(root.className).toContain("shadow-[var(--shadow-sm)]");
    const card = within(root);
    expect(card.getByText(property.name)).toBeInTheDocument();
    expect(card.getByTestId("re-property-value")).toHaveTextContent(formatCompactRupees(property.current_value));
    if (property.possession_status === "under_construction") {
      expect(card.getByText("Under construction")).toBeInTheDocument();
      expect(card.getByText("Amount paid so far")).toBeInTheDocument();
      expect(card.getByTestId("re-property-growth").textContent).toBe("–");
      expect(card.getByTestId("re-property-yield").textContent).toBe("–");
      expect(card.getByText("Growth and yield appear after possession.")).toBeInTheDocument();
    } else if (property.group === "land") {
      expect(card.getByText("Lease optional")).toBeInTheDocument();
      expect(card.queryByText("Not rented · add rent")).not.toBeInTheDocument();
      expect(card.getByTestId("re-property-growth")).toHaveTextContent(formatPercent(property.appreciation_pct));
      expect(card.getByTestId("re-property-stale")).toHaveTextContent(/Value last updated/);
      expect(card.getByTestId("re-property-stale").className).toContain("whitespace-nowrap");
      fireEvent.click(card.getByRole("button", { name: "Update" }));
      expect(onUpdateValue).toHaveBeenCalledWith(property.id);
      expect(onOpen).not.toHaveBeenCalled();
    } else {
      expect(card.getByText("Vacant")).toBeInTheDocument();
      const rentBtn = card.getByRole("button", { name: "Not rented · add rent" });
      expect(rentBtn.className.split(" ")).not.toContain("underline");
      fireEvent.click(rentBtn);
      expect(onAddRent).toHaveBeenCalledWith(property.id);
      expect(onOpen).not.toHaveBeenCalled();
      expect(card.queryByTestId("re-property-yield")).not.toBeInTheDocument();
      expect(card.getByTestId("re-property-loan")).toHaveTextContent(formatCompactRupees(property.loans));
      expect(card.getByTestId("re-property-net-value")).toHaveTextContent(formatCompactRupees(property.net_value));
    }
    view.unmount();
  }
});
