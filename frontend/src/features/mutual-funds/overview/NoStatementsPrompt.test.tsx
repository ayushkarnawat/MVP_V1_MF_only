import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { meeraNoStatements } from "../fixtures/synopsis";
import { NoStatementsPrompt } from "./NoStatementsPrompt";
it("no_statements_prompt_copy_and_both_import_actions", () => {
  const openImport = vi.fn(); render(<NoStatementsPrompt member={meeraNoStatements.member} flagOn={false} openImport={openImport} />);
  expect(screen.getByTestId("mf-01-noprompt")).toBeInTheDocument();
  expect(screen.getByText("Meera has no statements yet", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("Add a CAS statement for Meera and their funds, spread and allocation appear here. Until then they are left out of the family totals.", { exact: true })).toBeInTheDocument();
  expect(screen.getByTestId("mf-01-noprompt-upload").textContent).toBe("Upload Meera's CAS"); expect(screen.getByTestId("mf-01-noprompt-cams").textContent).toBe("Request it from CAMS");
  fireEvent.click(screen.getByTestId("mf-01-noprompt-upload")); fireEvent.click(screen.getByTestId("mf-01-noprompt-cams")); expect(openImport.mock.calls).toEqual([["meera"], ["meera"]]);
});
it("source_hidden_mf_central_slot_follows_the_flag", () => {
  const openImport = vi.fn(); const { rerender } = render(<NoStatementsPrompt member={meeraNoStatements.member} flagOn={false} openImport={openImport} />);
  expect(screen.getByTestId("mf-01-noprompt-mfc-note").textContent).toBe("Fetch from MF Central appears here once that service is live."); expect(screen.queryByRole("button", { name: "Fetch from MF Central" })).not.toBeInTheDocument();
  rerender(<NoStatementsPrompt member={meeraNoStatements.member} flagOn openImport={openImport} />);
  expect(screen.queryByTestId("mf-01-noprompt-mfc-note")).not.toBeInTheDocument(); expect(screen.getByRole("button", { name: "Fetch from MF Central" })).toBeInTheDocument();
});
