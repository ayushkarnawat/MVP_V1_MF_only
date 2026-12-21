import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ReviewBanner } from "./ReviewBanner";
import { ALPHA_NOTE } from "./fixtures";
import * as api from "./api";
vi.mock("./api", () => ({ snoozeReview: vi.fn(), addFollowUp: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
it("shows the review facts and snoozes the selected note for three months", async () => {
  vi.mocked(api.snoozeReview).mockResolvedValue({ ...ALPHA_NOTE, review_on: "2027-04-02" });
  const change = vi.fn(); render(<ReviewBanner note={ALPHA_NOTE} onChange={change} />);
  expect(screen.getByTestId("mf-02-review-banner")).toHaveTextContent("Review date reached (02 Jan 2027).");
  expect(screen.getByTestId("mf-02-review-banner")).toHaveTextContent("Since this note, Alpha Flexi Cap NAV is +19.1% and its category average +16.4%. How did the decision play out?");
  fireEvent.click(screen.getByTestId("mf-02-review-snooze"));
  await waitFor(() => expect(api.snoozeReview).toHaveBeenCalledWith(ALPHA_NOTE.id));
  await waitFor(() => expect(change).toHaveBeenCalledWith(expect.objectContaining({ review_on: "2027-04-02" })));
});
it("Add follow-up opens the returned note", async () => {
  const note = { ...ALPHA_NOTE, id: "follow-up" }; vi.mocked(api.addFollowUp).mockResolvedValue(note);
  const change = vi.fn(); render(<ReviewBanner note={ALPHA_NOTE} onChange={change} />);
  fireEvent.click(screen.getByTestId("mf-02-review-follow-up"));
  await waitFor(() => expect(api.addFollowUp).toHaveBeenCalledWith(ALPHA_NOTE.id));
  await waitFor(() => expect(change).toHaveBeenCalledWith(note));
});
