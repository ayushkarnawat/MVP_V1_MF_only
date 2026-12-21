import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router";
import { ReferencePage } from "./ReferencePage";
import { classesChanged, classOverrides } from "./debtFixtures";
import { referenceOps } from "./fixtures";
import { fetchClassesChanged, fetchClassOverrides } from "./referenceApi";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("ClassesChangedTable shows the real-route class change (debt-admin-classes-row)", async () => {
  vi.stubGlobal("fetch", async (path: string) => new Response(JSON.stringify(
    path.includes("classes_changed") ? classesChanged : [],
  ), { status: 200 }));
  render(<MemoryRouter initialEntries={["/admin/reference/classes_changed"]}>
    <Routes><Route path="/admin/reference/:tab" element={<ReferencePage me={referenceOps} />} /></Routes>
  </MemoryRouter>);
  const row = await screen.findByTestId("debt-admin-classes-row");
  expect(row).toHaveTextContent(classesChanged[0].name);
  expect(row).toHaveTextContent(classesChanged[0].heading!);
  expect(screen.getByText("Funds whose class changed since the last run")).toBeVisible();
  for (const name of ["Fund", "AMFI heading", "Before", "Now", "Action"]) {
    expect(screen.getByRole("columnheader", { name })).toBeVisible();
  }
  for (const tab of ["Overrides", "Classes changed", "Unknown headings"]) {
    expect(screen.getByText(tab, { exact: true })).toBeVisible();
  }
});

it("class-overrides API preserves the string value and numeric id", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(classOverrides)));
  vi.stubGlobal("fetch", fetch);
  await expect(fetchClassOverrides()).resolves.toEqual(classOverrides);
  expect(fetch).toHaveBeenCalledWith("/admin/api/reference/class_overrides", expect.objectContaining({ credentials: "same-origin" }));
});

it("class-change API reads the array without a rows envelope", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(classesChanged)));
  vi.stubGlobal("fetch", fetch);
  await expect(fetchClassesChanged("2026-11-30")).resolves.toEqual(classesChanged);
  expect(fetch).toHaveBeenCalledWith("/admin/api/reference/classes_changed?since=2026-11-30", expect.objectContaining({ credentials: "same-origin" }));
});
