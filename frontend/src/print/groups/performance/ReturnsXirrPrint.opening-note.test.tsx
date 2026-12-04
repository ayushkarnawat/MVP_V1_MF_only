import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { APPROXIMATE_COPY } from "../../../lib/approximateCopy";
import type { XirrBundle } from "../../../features/mutual-funds/types";
import { ReturnsXirrPrint } from "./ReturnsXirrPrint";

const bundle = (flag?: boolean): XirrBundle => ({
  lifetime: "0.12", current: "0.1", disclaimers: { lifetime: null, current: null },
  ...(flag === undefined ? {} : { has_opening_lot: flag }),
});
const show = (flag?: boolean) => render(<ReturnsXirrPrint load={{ status: "data", data: bundle(flag), retry: () => {} }} />);

describe("printed XIRR opening-balance note (A3)", () => {
  it("prints the approved wording when the flag is true", () => {
    show(true);
    expect(screen.getByTestId("print-opening-note")).toHaveTextContent(APPROXIMATE_COPY.note);
  });
  it("prints nothing when the flag is false or absent", () => {
    show(false);
    expect(screen.queryByTestId("print-opening-note")).toBeNull();
  });
  it("prints nothing when the key is absent", () => {
    show();
    expect(screen.queryByTestId("print-opening-note")).toBeNull();
  });
});
