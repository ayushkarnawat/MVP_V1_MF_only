import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import sources from "./data_sources.json";
import DataSourcesRoute from "./DataSourcesRoute";
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
it("loads golden data sources and their attribution", async () => {
  vi.spyOn(client, "cachedFetch").mockResolvedValue(Response.json(sources));
  render(<DataSourcesRoute />);
  expect(screen.getByRole("status")).toBeInTheDocument();
  expect(await screen.findByText(sources[0].used_for)).toBeInTheDocument();
  expect(screen.getByText(sources[3].attribution!)).toBeInTheDocument();
});
it("retries failures and handles empty sources", async () => {
  const request = vi.spyOn(client, "cachedFetch").mockResolvedValueOnce(Response.json({}, { status: 500 })).mockResolvedValue(Response.json([]));
  render(<DataSourcesRoute />);
  fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No data yet")).toBeInTheDocument();
  expect(request).toHaveBeenCalledTimes(2);
});
