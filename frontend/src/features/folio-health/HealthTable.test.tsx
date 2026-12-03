import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { HealthTable } from "./HealthTable";
import { fxNeedsAttention, fxAllFolios, fxSubmitted, fxUnknown, fxContacts } from "./fixtures";
import { folioHealthCopy as copy } from "./folioHealthCopy";
it("attention: six headers, five masked rows, source and chip tones; fix opens the row", () => {
  const onFix = vi.fn();
  render(<HealthTable rows={fxNeedsAttention.rows} variant="attention" onFix={onFix} onWhy={vi.fn()} />);
  expect(screen.getAllByRole("columnheader").map(node => node.textContent)).toEqual(["Who", "Fund house · fund", "Folio", "Check", "Source", ""]);
  for (const th of screen.getAllByRole("columnheader")) expect(th).toHaveAttribute("scope", "col");
  const rows = screen.getAllByTestId("mf-fh-row");
  expect(rows).toHaveLength(5);
  rows.forEach((row, i) => {
    const data = fxNeedsAttention.rows[i];
    expect(row).toHaveTextContent(data.folio_masked);
    expect(within(row).getByText(data.folio_masked).className).toMatch(/mono/);
    expect(within(row).getByTestId("mf-fh-chip")).toHaveAttribute("data-tone", data.severity === "high" ? "neg" : "warn");
    expect(row).not.toHaveAttribute("data-tone");
  });
  expect(within(rows[0]).getByTestId("mf-fh-source")).toHaveTextContent("CAS · detailed");
  expect(within(rows[0]).getByTestId("mf-fh-source")).toHaveTextContent("in 30 Sep, not in 31 Oct");
  expect(within(rows[2]).getByTestId("mf-fh-source")).toHaveTextContent("MF Central");
  expect(within(rows[2]).getByTestId("mf-fh-source")).toHaveTextContent("28 Nov 2026");
  const fix = screen.getByTestId(`mf-fh-fix-${fxNeedsAttention.rows[1].id}`);
  expect(fix).toHaveAccessibleName("How to fix: No nominee for Crest Mid Cap, folio ending 8820");
  fireEvent.click(fix);
  expect(onFix).toHaveBeenCalledWith(fxNeedsAttention.rows[1]);
});
it("submitted stays an issue and replaces How to fix with Request sent 20 Nov", () => {
  render(<HealthTable rows={fxSubmitted.rows} variant="attention" onFix={vi.fn()} onWhy={vi.fn()} />);
  expect(screen.getByText("Request sent 20 Nov")).toBeInTheDocument();
  expect(screen.queryByTestId(`mf-fh-fix-${fxSubmitted.rows[1].id}`)).not.toBeInTheDocument();
  expect(screen.getAllByTestId("mf-fh-row")).toHaveLength(5);
});
it("reference-only unknown rows have quiet Why actions", () => {
  const onWhy = vi.fn();
  render(<HealthTable rows={fxUnknown.rows} variant="attention" onFix={vi.fn()} onWhy={onWhy} />);
  const why = screen.getAllByTestId("mf-fh-why");
  expect(why).toHaveLength(3);
  expect(why[0]).toHaveTextContent("Why?");
  fireEvent.click(why[0]);
  expect(onWhy).toHaveBeenCalledWith(fxUnknown.rows[0]);
});
it("all folios shows nominee names, None, OK and the personal-data footer", () => {
  render(<HealthTable rows={fxAllFolios.all_folios} variant="all" onFix={vi.fn()} onWhy={vi.fn()} />);
  expect(screen.getByText("Priya Sharma (100%)")).toBeInTheDocument();
  expect(screen.getByText("Rahul Sharma (50%), Arjun Sharma (50%)")).toBeInTheDocument();
  expect(screen.getAllByText("None")[0].className).toMatch(/muted|mu/);
  expect(screen.getAllByText("OK")).toHaveLength(5);
  expect(screen.getByText(copy.nomineeFooter)).toBeInTheDocument();
  expect(document.body.textContent).not.toMatch(/\bYes ·/);
});
it("contact view renders masked contact values and never clear identifiers", () => {
  render(<HealthTable rows={fxContacts.rows} variant="contacts" onFix={vi.fn()} onWhy={vi.fn()} />);
  expect(screen.getByRole("columnheader", { name: "Email on the folio" })).toBeInTheDocument();
  expect(screen.getByRole("columnheader", { name: "Mobile on the folio" })).toBeInTheDocument();
  expect(screen.getAllByText(/p••••@gmail.com/)).toHaveLength(2);
  expect(document.body.textContent).not.toMatch(/[A-Za-z0-9._+-]{2,}@|\d{6}/);
});
