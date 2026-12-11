import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { RemindersSettingsBlock } from "./RemindersSettingsBlock";

const data = { family_limit: "one prompt a week, plus a monthly digest", property_value: "at 12 months, then every 6 months",
  loan_balance: "every 6 months", sgb_maturity: "60 days before", early_redemption_enabled: false, privacy_note: "note" };

it("stays read-only without edit callbacks", () => {
  render(<RemindersSettingsBlock data={data} kinds={[{ kind: "asset_value_stale", in_app: true, email: false }]} />);
  expect(screen.queryByRole("checkbox")).toBeNull();
});

it("reports a changed channel and leaves the weekly limit read-only", () => {
  const onChannelChange = vi.fn();
  render(<RemindersSettingsBlock data={data} onChannelChange={onChannelChange}
    kinds={[{ kind: "asset_value_stale", in_app: true, email: false }, { kind: "rent_renewal", in_app: true, email: null }]} />);
  expect(screen.getAllByRole("checkbox")).toHaveLength(2);
  fireEvent.click(screen.getByRole("checkbox", { name: /Property value Email/ }));
  expect(onChannelChange).toHaveBeenCalledWith("asset_value_stale", "email", true);
  expect(screen.getByText(data.family_limit)).toBeInTheDocument();
});
