import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ScorerReviewPage } from "./ScorerReviewPage";
import type { ScorerReviewPageProps } from "./ScorerReviewPage.props";
import { heldEmpty, heldMockup, scorerOwner, scorerViewer } from "./fixtures";
import { scorerReviewCopy as copy } from "./scorerReviewCopy";

const requests: { path: string; method: string; body?: unknown }[] = [];
let postFails = false;
beforeEach(() => {
  requests.length = 0;
  postFails = false;
  vi.stubGlobal("fetch", async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    requests.push({ path, method, ...(init.body ? { body: JSON.parse(String(init.body)) } : {}) });
    if (method === "POST") return new Response(JSON.stringify(postFails ? { detail: "Synthetic failure" } : { changed: 2 }), { status: postFails ? 500 : 200 });
    return new Response(JSON.stringify(heldEmpty));
  });
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function show(initialData = heldMockup, me: ScorerReviewPageProps["me"] = scorerOwner) {
  return render(<MemoryRouter><ScorerReviewPage initialData={initialData} me={me} /></MemoryRouter>);
}
function open(action: "publish" | "keep") {
  fireEvent.click(screen.getByTestId(`scorer-review-${action}`));
  const dialog = screen.getByTestId("scorer-review-dialog");
  expect(dialog).toHaveAttribute("role", "dialog");
  return dialog;
}
function enterReason(dialog: HTMLElement) {
  fireEvent.change(within(dialog).getByRole("textbox", { name: copy.reason }), { target: { value: "  Synthetic review complete  " } });
}

it("lists_held_rows_with_old_and_new_band_and_move", () => {
  show();
  expect(screen.getByTestId("scorer-review-page")).toBeVisible();
  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible();
  expect(screen.getByText(copy.subtitle)).toBeVisible();
  expect(screen.getByTestId("scorer-review-count")).toHaveTextContent(copy.count(3));
  expect(screen.getByText("as of 30 Nov 2026")).toBeVisible();
  const table = screen.getByTestId("scorer-review-table");
  for (const header of copy.headers) expect(within(table).getByRole("columnheader", { name: header })).toBeVisible();
  for (const data of heldMockup.rows) {
    const row = within(table).getByTestId(`scorer-review-row-${data.scheme_id}`);
    const cells = within(row).getAllByRole("cell");
    const oldIndex = copy.headers.indexOf("Last published") + 1;
    const newIndex = copy.headers.indexOf("New score") + 1;
    expect(cells[oldIndex]).toHaveTextContent(data.old_score!);
    expect(cells[oldIndex]).toHaveTextContent(data.old_band!);
    expect(cells[newIndex]).toHaveTextContent(data.new_score);
    expect(cells[newIndex]).toHaveTextContent(data.new_band);
    for (const text of [data.fund_name, data.plan, data.move, data.why]) expect(row).toHaveTextContent(text);
  }
});

it("rows_selected_by_default_and_toggle_updates_buttons", () => {
  show();
  const publish = screen.getByTestId("scorer-review-publish");
  const keep = screen.getByTestId("scorer-review-keep");
  expect(publish).toHaveAccessibleName(copy.publishSelected);
  expect(keep).toHaveAccessibleName(copy.keepOld);
  for (const row of heldMockup.rows) {
    const checkbox = screen.getByTestId(`scorer-review-select-${row.scheme_id}`);
    expect(checkbox).toBeChecked();
    fireEvent.click(checkbox);
  }
  expect(publish).toBeDisabled(); expect(keep).toBeDisabled();
  fireEvent.click(screen.getByTestId(`scorer-review-select-${heldMockup.rows[0].scheme_id}`));
  expect(publish).toBeEnabled(); expect(keep).toBeEnabled();
});

it("publish_opens_dialog_and_requires_reason", () => {
  show();
  const dialog = open("publish");
  expect(within(dialog).getByRole("heading", { name: "Publish 3 scores" })).toBeVisible();
  expect(within(dialog).getByText(copy.publishBody)).toBeVisible();
  expect(within(dialog).getByTestId("scorer-review-reason")).toHaveAccessibleName(copy.reason);
  const confirm = within(dialog).getByTestId("scorer-review-confirm");
  expect(confirm).toHaveAccessibleName(copy.publish);
  fireEvent.click(confirm);
  expect(requests).toHaveLength(0);
  fireEvent.change(within(dialog).getByTestId("scorer-review-reason"), { target: { value: "   " } });
  fireEvent.click(confirm);
  expect(requests).toHaveLength(0);
  const cancel = within(dialog).getByTestId("scorer-review-cancel");
  expect(cancel).toHaveAccessibleName(copy.cancel);
  fireEvent.click(cancel);
  expect(screen.queryByTestId("scorer-review-dialog")).not.toBeInTheDocument();
});

it("confirm_posts_publish_with_selected_ids_and_reason_then_refetches", async () => {
  show();
  fireEvent.click(screen.getByTestId(`scorer-review-select-${heldMockup.rows[1].scheme_id}`));
  const dialog = open("publish");
  expect(within(dialog).getByRole("heading", { name: "Publish 2 scores" })).toBeVisible();
  enterReason(dialog);
  fireEvent.click(within(dialog).getByTestId("scorer-review-confirm"));
  await waitFor(() => expect(requests).toEqual([
    { path: "/admin/api/scorer-v2/publish", method: "POST", body: { as_of: "2026-11-30", scheme_ids: [heldMockup.rows[0].scheme_id, heldMockup.rows[2].scheme_id], reason: "Synthetic review complete" } },
    { path: "/admin/api/scorer-v2/held", method: "GET" },
  ]));
  await waitFor(() => expect(screen.queryByTestId("scorer-review-dialog")).not.toBeInTheDocument());
  expect(await screen.findByTestId("scorer-review-empty")).toHaveTextContent(copy.empty);
  expect(screen.getByRole("status")).toHaveTextContent(copy.NEW_saved);
});

it("keep_posts_keep", async () => {
  show();
  fireEvent.click(screen.getByTestId(`scorer-review-select-${heldMockup.rows[0].scheme_id}`));
  fireEvent.click(screen.getByTestId(`scorer-review-select-${heldMockup.rows[1].scheme_id}`));
  const dialog = open("keep");
  expect(within(dialog).getByRole("heading", { name: copy.keepTitle(1) })).toBeVisible();
  expect(within(dialog).getByText(copy.keepBody)).toBeVisible();
  const confirm = within(dialog).getByTestId("scorer-review-confirm");
  expect(confirm).toHaveAccessibleName(copy.keep);
  fireEvent.click(confirm);
  expect(requests).toHaveLength(0);
  enterReason(dialog);
  fireEvent.click(confirm);
  await waitFor(() => expect(requests).toEqual([
    { path: "/admin/api/scorer-v2/keep", method: "POST", body: { as_of: "2026-11-30", scheme_ids: [heldMockup.rows[2].scheme_id], reason: "Synthetic review complete" } },
    { path: "/admin/api/scorer-v2/held", method: "GET" },
  ]));
  await waitFor(() => expect(screen.queryByTestId("scorer-review-dialog")).not.toBeInTheDocument());
  expect(await screen.findByTestId("scorer-review-empty")).toHaveTextContent(copy.empty);
});

it("empty_state_when_no_rows", () => {
  show(heldEmpty);
  expect(screen.getByTestId("scorer-review-empty")).toHaveTextContent(copy.empty);
  expect(screen.queryAllByTestId(/^scorer-review-row-/)).toHaveLength(0);
  for (const id of ["scorer-review-publish", "scorer-review-keep"]) {
    const button = screen.queryByTestId(id);
    if (button) expect(button).toBeDisabled();
  }
});

it("buttons_hidden_without_scorer_review_permission", () => {
  const view = show(heldMockup, scorerViewer);
  expect(screen.queryByTestId("scorer-review-publish")).not.toBeInTheDocument();
  expect(screen.queryByTestId("scorer-review-keep")).not.toBeInTheDocument();
  view.rerender(<MemoryRouter><ScorerReviewPage initialData={heldMockup} /></MemoryRouter>);
  expect(screen.queryByTestId("scorer-review-publish")).not.toBeInTheDocument();
  expect(screen.queryByTestId("scorer-review-keep")).not.toBeInTheDocument();
});

it("error_shows_error_line_and_keeps_dialog_open", async () => {
  postFails = true;
  show();
  const dialog = open("publish");
  enterReason(dialog);
  fireEvent.click(within(dialog).getByTestId("scorer-review-confirm"));
  expect(await screen.findByTestId("scorer-review-error")).toHaveTextContent(copy.NEW_error);
  expect(screen.getByTestId("scorer-review-dialog")).toBeVisible();
  expect(within(dialog).getByTestId("scorer-review-reason")).toHaveValue("  Synthetic review complete  ");
  expect(within(dialog).getByTestId("scorer-review-confirm")).toBeEnabled();
  expect(requests).toHaveLength(1);
  expect(requests[0].path).toBe("/admin/api/scorer-v2/publish");
  expect(screen.queryByText(copy.NEW_saved)).not.toBeInTheDocument();
  for (const row of heldMockup.rows) expect(screen.getByTestId(`scorer-review-select-${row.scheme_id}`)).toBeChecked();
});
