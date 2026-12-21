import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { DataSourcesPage } from "./DataSourcesPage";
import dataSourcesText from "./data_sources.json?raw";

const sources: { key: string; name: string; used_for: string; update_cadence: string; attribution: string | null }[] = JSON.parse(dataSourcesText);

it("data sources page lists AMFI, RBI, NHB RESIDEX, India Post (GODL-India), states (W8)", () => {
  render(<DataSourcesPage sources={sources} />);
  expect(screen.getByRole("heading", { name: "Where gold and property numbers come from" })).toBeInTheDocument();
  const table = within(screen.getByRole("table"));
  expect(table.getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(["Data", "Source", "Used for", "Updated"]);
  expect(table.getAllByRole("row")).toHaveLength(7);
  for (const source of sources) {
    const row = within(table.getByRole("row", { name: new RegExp(source.name) }));
    expect(row.getByText(source.name)).toBeInTheDocument();
    expect(row.getByText(source.used_for)).toBeInTheDocument();
    expect(row.getByText(source.update_cadence)).toBeInTheDocument();
    if (source.attribution) expect(screen.getByText(source.attribution)).toBeInTheDocument();
  }
  expect(screen.getByText("The Unifolio gold rate and index estimates are our own estimates from the public sources above. They are not valuations and are not for tax, loan, legal or sale purposes.")).toBeInTheDocument();
});

it("first_column_has_a_label_on_every_row", () => {
  render(<DataSourcesPage sources={sources} />);
  const rows = within(screen.getByRole("table")).getAllByRole("row").slice(1);
  expect(rows.length).toBe(sources.length);
  for (const row of rows) {
    const firstCell = within(row).getAllByRole("cell")[0];
    expect(firstCell.textContent?.trim()).not.toBe("");
  }
});

it("unloaded_source_says_not_yet_loaded", () => {
  render(
    <DataSourcesPage
      sources={[
        {
          key: "nhb",
          name: "NHB RESIDEX",
          used_for: "City house price indices",
          update_cadence: null,
          attribution: null,
          status: "not_loaded",
        },
      ]}
    />
  );
  expect(screen.getByText("Not yet loaded")).toBeInTheDocument();
});
