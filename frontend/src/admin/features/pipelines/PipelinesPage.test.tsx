import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { PipelinesPage } from "./PipelinesPage";
import { dueListMockup, pipelinesOps, pipelinesSupport } from "./fixtures";
import { pipelinesCopy as copy } from "./pipelinesCopy";
import { fetchDueList, uploadIntake } from "./pipelinesApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = pipelinesOps) { return render(<MemoryRouter><PipelinesPage initialData={dueListMockup} me={me} /></MemoryRouter>); }
it("state 5 shows the exact due-list copy and nine rows with Kotak Late", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  for (const text of [copy.dropFiles, copy.collector, ...copy.segments, copy.lateTitle, copy.lateBody, copy.footer]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  expect(screen.getByTestId("mf-ad-pipelines-seg")).toBeVisible(); expect(screen.getByTestId("mf-ad-pipelines-drop")).toBeVisible();
  for (const head of copy.headers.filter(Boolean)) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-pipelines-due-row"); expect(rows).toHaveLength(9);
  rows.forEach((row, i) => { const data = dueListMockup.rows[i]; for (const text of [data.fund_house, data.what, data.usual_day, data.status, data.last_done]) expect(row).toHaveTextContent(text); if (data.note) expect(row).toHaveTextContent(data.note); expect(within(row).getByRole("link", { name: copy.openPage })).toHaveAttribute("href", data.source_url); });
  expect(rows[1]).toHaveTextContent("Kotak Mahindra"); expect(rows[1]).toHaveTextContent("Late");
});
it("Support has no upload write button", () => { show(pipelinesSupport); expect(screen.queryByTestId("mf-ad-pipelines-drop")).not.toBeInTheDocument(); expect(screen.queryByRole("button", { name: copy.dropFiles })).not.toBeInTheDocument(); });
it("fetchDueList uses the admin intake gateway", async () => {
  const fetch = vi.fn(async () => new Response(JSON.stringify(dueListMockup))); vi.stubGlobal("fetch", fetch);
  await expect(fetchDueList("2026-11-30")).resolves.toEqual(dueListMockup);
  expect(fetch).toHaveBeenCalledWith("/admin/api/pipelines/due?period=2026-11-30", expect.objectContaining({ credentials: "same-origin", cache: "no-store" }));
});
it("uploads multipart files without a JSON content type", async () => {
  let init: RequestInit = {};
  vi.stubGlobal("fetch", async (path: string, options: RequestInit) => { expect(path).toBe("/admin/api/pipelines/intake"); init = options; return new Response("[]"); });
  const file = new File(["%PDF-synthetic"], "synthetic.pdf", { type: "application/pdf" }); await uploadIntake([file]);
  expect(init.body).toBeInstanceOf(FormData); expect((init.body as FormData).getAll("files")).toEqual([file]);
  expect(new Headers(init.headers).has("Content-Type")).toBe(false);
});
