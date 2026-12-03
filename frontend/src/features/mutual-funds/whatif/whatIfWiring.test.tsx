import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { familyScope, sellStepBeacon } from "../fixtures/whatIfFixtures";
import { WhatIfPage } from "./WhatIfPage";
import * as transport from "./whatIfApi";

vi.mock("./whatIfApi", () => ({ runWhatIf: vi.fn(), searchFunds: vi.fn(), saveWhatIfNote: vi.fn() }));

it("leaves the member picker after choosing a member", () => {
  render(<WhatIfPage {...familyScope} />);
  fireEvent.click(screen.getByRole("button", { name: familyScope.members[1].name }));
  expect(screen.queryByTestId("mf-wi-pick-member")).toBeNull();
  expect(screen.getByTestId("mf-wi-member-chip")).toHaveTextContent(familyScope.members[1].name);
});

it("refreshes Screen A from the server after editing a sale", async () => {
  vi.mocked(transport.runWhatIf).mockResolvedValue({ ...sellStepBeacon.response, facts: ["updated server fact"] });
  render(<WhatIfPage {...sellStepBeacon} />);
  fireEvent.change(screen.getByTestId("mf-wi-sell-amount"), { target: { value: "123456.78" } });
  await waitFor(() => expect(transport.runWhatIf).toHaveBeenCalled());
  expect(vi.mocked(transport.runWhatIf).mock.calls.at(-1)?.[0].sells[0].value).toBe("123456.78");
  await waitFor(() => expect(screen.getByText("updated server fact")).toBeInTheDocument());
});
