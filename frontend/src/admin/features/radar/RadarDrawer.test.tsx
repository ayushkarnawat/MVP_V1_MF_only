import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { radarDecision, radarItem, radarItemAction, radarItemBare, radarOps, radarOwner } from "./fixtures";
import { radarCopy as copy } from "./radarCopy";
import { RadarDrawer } from "./RadarDrawer";
import { RadarPage } from "./RadarPage";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

function stubClipboard(writeText: (text: string) => Promise<void>) {
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText },
  });
}

function getRequestInfo(input: string | URL | Request, init?: RequestInit) {
  const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
  const method = init?.method ?? (input instanceof Request ? input.method : "GET");
  const body = typeof init?.body === "string" ? init.body : undefined;
  return { url, method, body };
}

it("shows the item as approved", () => {
  render(
    <RadarDrawer
      item={radarItem}
      fallbackTitle={radarItem.title}
      canTriage
      onClose={() => {}}
      onCopy={() => {}}
      onDecide={() => {}}
    />,
  );

  expect(screen.getByRole("heading", { name: radarItem.title })).toBeVisible();
  expect(screen.getByText("SEBI circular · 18 Dec 2026 · 5 pages")).toBeVisible();
  expect(screen.getByText("Dates found in the document")).toBeVisible();
  expect(screen.getByText("“…shall come into force with effect from April 08, 2027.”")).toBeVisible();
  expect(screen.getByText("8 Apr 2027")).toBeVisible();
  expect(screen.getByText("Words that matched")).toBeVisible();
  expect(screen.getByText("advertisement")).toBeVisible();
  expect(screen.getByText("Touches in our app")).toBeVisible();
  expect(screen.getByText("Disclaimers, how we show returns and scores")).toBeVisible();
  expect(screen.getByText("services/legal/ · content versions · text files")).toBeVisible();
  expect(screen.getByText("Usually needs")).toBeVisible();
  expect(screen.getByText("A lawyer first, then text changes")).toBeVisible();

  const pdfLink = screen.getByRole("link", { name: "Open the PDF" });
  expect(pdfLink).toHaveAttribute("href", radarItem.pdf_url);
  expect(pdfLink).toHaveAttribute("target", "_blank");
  expect(pdfLink).toHaveAttribute("rel", "noopener noreferrer");

  expect(screen.getByRole("button", { name: "Copy for Claude" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Action needed" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Noted" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Not relevant" })).toBeVisible();
});

it("shows an item with no dates, words, areas or PDF", () => {
  render(
    <RadarDrawer
      item={radarItemBare}
      fallbackTitle={radarItemBare.title}
      canTriage
      onClose={() => {}}
      onCopy={() => {}}
      onDecide={() => {}}
    />,
  );

  expect(screen.getByText("SEBI regulation · 10 Oct 2026")).toBeVisible();
  expect(screen.getByText("None found. Open the PDF to check.")).toBeVisible();
  expect(screen.queryByText("Words that matched")).not.toBeInTheDocument();
  expect(screen.getByText("Nothing on our map")).toBeVisible();
  expect(screen.queryByText("Usually needs")).not.toBeInTheDocument();

  const pageLink = screen.getByRole("link", { name: "Open the page" });
  expect(pageLink).toHaveAttribute("href", radarItemBare.page_url);
});

it("copies the server's text and says so", async () => {
  const writeText = vi.fn(() => Promise.resolve());
  stubClipboard(writeText);
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(radarItem)))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));
  const copyBtn = await screen.findByRole("button", { name: "Copy for Claude" });
  fireEvent.click(copyBtn);

  await waitFor(() => {
    expect(writeText).toHaveBeenCalledWith(radarItem.copy_text);
  });
  expect(await screen.findByRole("status")).toHaveTextContent(copy.toast.copiedFull);
});

it("says so when the text could not be read, and when copying is refused", async () => {
  const writeText = vi
    .fn<() => Promise<void>>()
    .mockResolvedValueOnce(undefined)
    .mockRejectedValueOnce(new Error("denied"));
  stubClipboard(writeText);
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(radarItemBare)))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));
  const copyBtn = await screen.findByRole("button", { name: "Copy for Claude" });

  fireEvent.click(copyBtn);
  expect(await screen.findByRole("status")).toHaveTextContent(copy.toast.copiedNoText);

  fireEvent.click(copyBtn);
  expect(await screen.findByRole("status")).toHaveTextContent(copy.toast.copyRefused);
});

it("asks for a deadline and a note on Action needed, only a note on the others", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(radarItem)))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));

  fireEvent.click(await screen.findByRole("button", { name: "Action needed" }));
  expect(screen.getByRole("heading", { name: "Action needed" })).toBeVisible();
  expect(screen.getByLabelText("Deadline")).toHaveValue("2027-04-08");
  expect(screen.getByLabelText("Deadline")).toHaveAttribute("min", radarDecision.today);
  expect(screen.getByText("Emails go out 30, 14 and 3 days before.")).toBeVisible();
  expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();

  fireEvent.change(screen.getByLabelText("Note"), { target: { value: "Ask the lawyer" } });
  expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();

  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  fireEvent.click(screen.getByRole("button", { name: "Noted" }));
  expect(screen.getByRole("heading", { name: "Noted" })).toBeVisible();
  expect(screen.queryByLabelText("Deadline")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
});

it("does not offer or accept a deadline that has passed", async () => {
  const past = { ...radarItem, date_found: "2026-12-01" };
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(past)))),
  );
  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));
  fireEvent.click(await screen.findByRole("button", { name: "Action needed" }));
  expect(screen.getByLabelText("Deadline")).toHaveValue("");
  fireEvent.change(screen.getByLabelText("Note"), { target: { value: "Ask the lawyer" } });
  fireEvent.change(screen.getByLabelText("Deadline"), { target: { value: "2026-12-01" } });
  expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Deadline"), { target: { value: radarDecision.today } });
  expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
});

it("says Done, not Action needed, once an item with a deadline is done", () => {
  render(
    <RadarDrawer
      item={{ ...radarItemAction, status: "done" }}
      fallbackTitle=""
      canTriage={false}
      onClose={() => {}}
      onCopy={() => {}}
      onDecide={() => {}}
    />,
  );
  expect(screen.getByText(/^Done by /)).toBeVisible();
  expect(screen.queryByText(/^Action needed by/)).not.toBeInTheDocument();
});

it("sends one request when Save is clicked twice", async () => {
  let resolvePost!: (res: Response) => void;
  const fetchMock = vi.fn((input: string | URL | Request, init?: RequestInit) => {
    const { url, method } = getRequestInfo(input, init);
    if (url === "/admin/api/radar/1" && method === "GET") {
      return Promise.resolve(new Response(JSON.stringify(radarItem)));
    }
    if (url === "/admin/api/radar/1/decision" && method === "POST") {
      return new Promise<Response>((resolve) => {
        resolvePost = resolve;
      });
    }
    if (url === "/admin/api/radar?tab=decision&page=1" && method === "GET") {
      return Promise.resolve(new Response(JSON.stringify(radarDecision)));
    }
    return Promise.reject(new Error(`Unexpected request: ${method} ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));
  fireEvent.click(await screen.findByRole("button", { name: "Noted" }));

  fireEvent.change(screen.getByLabelText("Note"), { target: { value: "Covered already" } });
  const saveBtn = screen.getByRole("button", { name: "Save" });
  fireEvent.click(saveBtn);
  fireEvent.click(saveBtn);

  const postCalls = fetchMock.mock.calls.filter(([input, init]) => {
    const info = getRequestInfo(input, init);
    return info.url === "/admin/api/radar/1/decision" && info.method === "POST";
  });
  expect(postCalls).toHaveLength(1);
  expect(postCalls[0][1]?.body).toBe(
    JSON.stringify({ status: "noted", deadline: null, note: "Covered already" }),
  );
  expect(screen.getByRole("button", { name: "Saving…" })).toBeDisabled();

  resolvePost(new Response(JSON.stringify({ ...radarItem, status: "noted", note: "Covered already" })));
  expect(await screen.findByRole("status")).toHaveTextContent("Saved");
});

it("keeps the note when saving fails", async () => {
  const fetchMock = vi.fn((input: string | URL | Request, init?: RequestInit) => {
    const { url, method } = getRequestInfo(input, init);
    if (url === "/admin/api/radar/1" && method === "GET") {
      return Promise.resolve(new Response(JSON.stringify(radarItem)));
    }
    if (url === "/admin/api/radar/1/decision" && method === "POST") {
      return Promise.resolve(new Response("error", { status: 500 }));
    }
    return Promise.reject(new Error(`Unexpected request: ${method} ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));
  fireEvent.click(await screen.findByRole("button", { name: "Noted" }));

  const noteField = screen.getByLabelText("Note");
  fireEvent.change(noteField, { target: { value: "Keep this note" } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("Not saved. Try again.");
  expect(noteField).toHaveValue("Keep this note");
});

it("offers Done on an item in Action", () => {
  render(
    <RadarDrawer
      item={radarItemAction}
      fallbackTitle={radarItemAction.title}
      canTriage
      onClose={() => {}}
      onCopy={() => {}}
      onDecide={() => {}}
    />,
  );

  expect(screen.getByText("SEBI circular · 8 May 2026 · 1 page")).toBeVisible();
  expect(
    screen.getByText("Action needed by 8 Apr 2027, set by Asha: Ask the lawyer whether the code covers us."),
  ).toBeVisible();
  expect(screen.getByRole("button", { name: "Done" })).toBeVisible();
  expect(screen.queryByRole("button", { name: "Action needed" })).not.toBeInTheDocument();
});

it("hides the decision buttons and Check now without radar.triage", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(radarItem)))),
  );

  render(<RadarPage me={radarOps} initialData={radarDecision} />);
  expect(screen.queryByRole("button", { name: "Check now" })).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: radarItem.title }));
  expect(await screen.findByRole("button", { name: "Copy for Claude" })).toBeVisible();
  expect(screen.queryByRole("button", { name: "Action needed" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Noted" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Not relevant" })).not.toBeInTheDocument();
});

it("checks now, waits for a new time, and stops when the page is left", async () => {
  vi.useFakeTimers();
  let listCalls = 0;
  const fetchMock = vi.fn((input: string | URL | Request, init?: RequestInit) => {
    const { url, method } = getRequestInfo(input, init);
    if (url === "/admin/api/radar/check-now" && method === "POST") {
      return Promise.resolve(new Response(JSON.stringify({ execution_id: 42 })));
    }
    if (url === "/admin/api/radar?tab=decision&page=1" && method === "GET") {
      listCalls += 1;
      const checkedAt = listCalls >= 2 ? "2026-12-26T07:45:00Z" : radarDecision.checked_at;
      return Promise.resolve(
        new Response(JSON.stringify({ ...radarDecision, checked_at: checkedAt })),
      );
    }
    return Promise.reject(new Error(`Unexpected request: ${method} ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  const { unmount } = render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  const checkBtn = screen.getByRole("button", { name: "Check now" });

  await act(async () => {
    fireEvent.click(checkBtn);
    await Promise.resolve();
  });
  expect(screen.getByRole("button", { name: "Checking…" })).toBeDisabled();

  await act(async () => {
    await vi.advanceTimersByTimeAsync(10_000);
  });
  expect(listCalls).toBe(1);
  expect(screen.getByRole("button", { name: "Checking…" })).toBeDisabled();

  await act(async () => {
    await vi.advanceTimersByTimeAsync(10_000);
  });
  expect(listCalls).toBe(2);
  expect(screen.getByText("Last read 13:15 · 7 of 7 pages OK")).toBeVisible();
  expect(screen.getByRole("button", { name: "Check now" })).toBeEnabled();

  // Start another check and leave the page before it finishes polling.
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Check now" }));
    await Promise.resolve();
  });
  unmount();

  const callsAfterUnmount = fetchMock.mock.calls.length;
  await act(async () => {
    await vi.advanceTimersByTimeAsync(30_000);
  });
  expect(fetchMock.mock.calls.length).toBe(callsAfterUnmount);
});

it("closes with Escape and gives the focus back to the title", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(radarItem)))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  const titleBtn = screen.getByRole("button", { name: radarItem.title });
  titleBtn.focus();
  fireEvent.click(titleBtn);

  const dialog = await screen.findByRole("dialog");
  expect(await screen.findByRole("button", { name: "Copy for Claude" })).toBeVisible();

  fireEvent.keyDown(dialog, { key: "Escape" });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(titleBtn).toHaveFocus();
});
