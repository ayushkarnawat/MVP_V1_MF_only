import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import ownerJson from "../fixtures/wire/admin_me.json";
import settingsJson from "../fixtures/wire/admin_settings.json";
import searchJson from "../fixtures/wire/admin_search_users.json";
import type { AdminMe } from "../lib/adminTypes";
import { ADMIN_NAV } from "../lib/adminNav";
import { matchPages, matchSettings, userResults } from "./adminSearch";
import { TopSearch } from "./TopSearch";

const owner = ownerJson as AdminMe;
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("finds pages by their name or a word people use for them", () => {
  const first = (q: string) => matchPages(ADMIN_NAV, q)[0]?.to;
  expect(first("pipelines")).toBe("/admin/pipelines");
  expect(first("users")).toBe("/admin/users");
  expect(first("settings")).toBe("/admin/settings");
  expect(first("vault")).toBe("/admin/content");
  expect(first("consent")).toBe("/admin/content");
  expect(first("jobs")).toBe("/admin/jobs");
  expect(first("System")).toBe("/admin/system");
  expect(matchPages(ADMIN_NAV, "zzzqqq")).toEqual([]);
});

it("finds settings by key and names a phone-only user by the phone", () => {
  const keys = settingsJson.map(row => row.key);
  expect(matchSettings(keys, "score_visible").map(r => r.label)).toEqual(["explore.score_visible"]);
  expect(matchSettings(keys, "explore.rank").length).toBe(5);
  expect(userResults(searchJson)[0]).toMatchObject({ label: "Phone ending 0001", to: `/admin/users/${searchJson[0].account_id}` });
});

function Where() { return <p data-testid="where">{useLocation().pathname}</p>; }
function show() {
  vi.stubGlobal("fetch", async (path: string) => new Response(JSON.stringify(
    path.startsWith("/admin/api/settings") ? settingsJson : path.startsWith("/admin/api/search") ? (path.includes("asha") ? searchJson : []) : [])));
  return render(<MemoryRouter initialEntries={["/admin/system"]}><TopSearch me={owner} /><Routes><Route path="*" element={<Where />} /></Routes></MemoryRouter>);
}

it("Enter on a page name opens that page", async () => {
  show();
  const box = screen.getByTestId("mf-ad-search");
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: "users" } });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(screen.getByTestId("where")).toHaveTextContent("/admin/users");
  fireEvent.change(box, { target: { value: "settings" } });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(screen.getByTestId("where")).toHaveTextContent("/admin/settings");
});

it("lists a matching user account, and says clearly when nothing matches", async () => {
  show();
  const box = screen.getByTestId("mf-ad-search");
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: "asha" } });
  await waitFor(() => expect(screen.getByTestId("mf-ad-search-results")).toHaveTextContent("Phone ending 0001"));
  fireEvent.change(box, { target: { value: "zzzqqq" } });
  await waitFor(() => expect(screen.getByTestId("mf-ad-search-results")).toHaveTextContent("Nothing matches “zzzqqq”"));
  fireEvent.keyDown(box, { key: "Enter" });
  expect(screen.getByTestId("where")).toHaveTextContent("/admin/system");
});
