import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { GainsByFundHouse } from "./GainsByFundHouse";
import { report } from "../fixtures/taxGainsFixtures";
it("07/1 uses the server's four-place percentage for AMC bars", () => {
  render(<GainsByFundHouse rows={report.data.by_amc} />);
  expect(screen.getAllByTestId("mf-tg-amc-row")).toHaveLength(3);
  expect(screen.getAllByTestId("mf-tg-amc-bar-lt")[0]).toHaveStyle({ width: "97.3077%" });
  expect(screen.getAllByTestId("mf-tg-amc-bar-st")[2]).toHaveStyle({ width: "32.5385%" });
});
