import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import { formatRupees } from "../exploreFormat";
import rawSeries from "../fixtures/calc_series.json";
import type { CalcSeriesResult } from "../types";
import { CalcTile } from "./CalcTile";

const series = rawSeries as unknown as CalcSeriesResult;

it("shows a five thousand monthly SIP since launch and opens the calculator", () => {
  const onOpen = vi.fn();
  render(<CalcTile series={series} onOpen={onOpen} />);
  expect(screen.getByTestId("ex-calc-tile")).toHaveTextContent(copy.calculator.tile);
  expect(screen.getByTestId("ex-calc-tile")).toHaveTextContent(formatRupees("18750"));
  fireEvent.click(screen.getByRole("button", { name: copy.calculator.open }));
  expect(onOpen).toHaveBeenCalledOnce();
});
it("shows nothing when there are no loaded prices", () => {
  render(<CalcTile series={{ ...series, fund: [] }} onOpen={vi.fn()} />);
  expect(screen.queryByTestId("ex-calc-tile")).not.toBeInTheDocument();
});
