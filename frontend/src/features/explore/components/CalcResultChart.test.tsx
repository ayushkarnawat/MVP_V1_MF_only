import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { replay } from "../calc/replay";
import type { CalcInput } from "../types";
import golden from "../calc/replay.golden.json";
import series from "../fixtures/calc_series.json";
import { exploreCopy as copy } from "../exploreCopy";
import { CalcResultChart } from "./CalcResultChart";

it("shows the fund, invested money and benchmark growth when available", () => {
  const points = series.fund.map(point => ({ ...point, benchmarkValue: "100" }));
  const result = replay(points, golden[0].input as CalcInput);
  render(<CalcResultChart result={result} />);
  const chart = screen.getByTestId("ex-calc-chart");
  expect(within(chart).getByRole("img")).toHaveAccessibleName();
  expect(chart).toHaveTextContent(copy.calculator.yourValue);
  expect(chart).toHaveTextContent(copy.calculator.moneyPutIn);
  expect(chart).toHaveTextContent(copy.calculator.sameMoney);
});
it("omits missing benchmark and category series without an error", () => {
  render(<CalcResultChart result={replay(series.fund, golden[0].input as CalcInput)} />);
  expect(screen.getByTestId("ex-calc-chart")).toBeInTheDocument();
  expect(screen.queryByText(copy.calculator.sameMoney, { exact: false })).not.toBeInTheDocument();
  expect(screen.queryByText(copy.calculator.category, { exact: true })).not.toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});
