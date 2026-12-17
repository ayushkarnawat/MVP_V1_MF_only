import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { WorthNoting } from "./WorthNoting";
import { DRAFT_OVERLAP, WORTH_NOTING } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
import * as api from "./api";
vi.mock("./api", () => ({ dismissEvent: vi.fn(), getEventDraft: vi.fn(), createNote: vi.fn() }));
afterEach(cleanup);
beforeEach(() => { vi.resetAllMocks(); vi.mocked(api.dismissEvent).mockResolvedValue(); vi.mocked(api.getEventDraft).mockResolvedValue(structuredClone(DRAFT_OVERLAP)); });
it("state 2 shows four cards with every card's reference copy", () => {
  render(<WorthNoting data={WORTH_NOTING} onDraft={vi.fn()} onSeeAll={vi.fn()} onManage={vi.fn()} />);
  expect(screen.getByText(copy.worthNoting, { exact: true })).toBeVisible();
  expect(screen.getByText(copy.worthNotingSubtitle, { exact: true })).toBeVisible();
  const cards = screen.getAllByTestId("mf-02-wn-card");
  expect(cards).toHaveLength(4);
  cards.forEach((card, i) => {
    for (const text of [WORTH_NOTING.items[i].label, WORTH_NOTING.items[i].text, WORTH_NOTING.items[i].source_label]) expect(card).toHaveTextContent(text);
    expect(within(card).getByTestId("mf-02-wn-note")).toHaveTextContent(copy.noteThis);
    expect(within(card).getByTestId("mf-02-wn-dismiss")).toHaveAccessibleName();
  });
});
it("dismiss calls dismissEvent and removes only that card", async () => {
  render(<WorthNoting data={WORTH_NOTING} onDraft={vi.fn()} onSeeAll={vi.fn()} onManage={vi.fn()} />);
  fireEvent.click(within(screen.getAllByTestId("mf-02-wn-card")[0]).getByTestId("mf-02-wn-dismiss"));
  await waitFor(() => expect(api.dismissEvent).toHaveBeenCalledWith("overlap-event"));
  await waitFor(() => expect(screen.getAllByTestId("mf-02-wn-card")).toHaveLength(3));
  expect(screen.queryByText(WORTH_NOTING.items[0].text)).not.toBeInTheDocument();
  expect(screen.getByText(WORTH_NOTING.items[1].text)).toBeVisible();
});
it("Note this loads an unsaved editor JSON draft without creating a note", async () => {
  const draft = vi.fn();
  render(<WorthNoting data={WORTH_NOTING} onDraft={draft} onSeeAll={vi.fn()} onManage={vi.fn()} />);
  fireEvent.click(screen.getAllByTestId("mf-02-wn-note")[0]);
  await waitFor(() => expect(api.getEventDraft).toHaveBeenCalledWith("overlap-event"));
  await waitFor(() => expect(draft).toHaveBeenCalledWith(DRAFT_OVERLAP));
  expect(api.createNote).not.toHaveBeenCalled();
});
it("see_all_and_manage_are_not_rendered", () => {
  render(<WorthNoting data={WORTH_NOTING} onDraft={vi.fn()} onSeeAll={vi.fn()} onManage={vi.fn()} />);
  expect(screen.queryByTestId("mf-02-wn-see-all")).toBeNull();
  expect(screen.queryByRole("button", { name: copy.manage })).toBeNull();
  expect(screen.queryByRole("button", { name: /See all/i })).toBeNull();
});
