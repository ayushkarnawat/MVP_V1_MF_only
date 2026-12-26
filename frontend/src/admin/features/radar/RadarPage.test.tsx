import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import type { AdminMe } from "../../lib/adminTypes";
import { AdminSidebar } from "../../shell/AdminSidebar";
import { radarAhead, radarAll, radarDecision, radarOps, radarOwner, radarQuiet } from "./fixtures";
import type { RadarList } from "./radarApi";
import { radarCopy as copy } from "./radarCopy";
import { RadarPage } from "./RadarPage";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("shows the four tiles as approved", () => {
  render(<RadarPage me={radarOwner} initialData={radarDecision} />);

  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible();
  expect(screen.getByText(copy.subtitle)).toBeVisible();
  expect(screen.getByText("Last read 13:05 · 7 of 7 pages OK")).toBeVisible();

  expect(screen.getAllByText("Needs a decision").length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText("3")).toBeVisible();
  expect(screen.getByText("Newest: 18 Dec")).toBeVisible();

  expect(screen.getByText("Next date")).toBeVisible();
  expect(screen.getByText("9 days")).toBeVisible();
  expect(screen.getByText("4 Jan · large, mid and small cap list")).toBeVisible();

  expect(screen.getAllByText("Action").length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText("1")).toBeVisible();
  expect(screen.getByText("With a developer")).toBeVisible();

  expect(screen.getByText("Published this month")).toBeVisible();
  expect(screen.getByText("9")).toBeVisible();
  expect(screen.getByText("SEBI circulars")).toBeVisible();
});

it("shows a quiet day", () => {
  render(<RadarPage me={radarOwner} initialData={radarQuiet} />);

  expect(screen.getByText("All clear")).toBeVisible();
  expect(screen.getByText("Nothing open")).toBeVisible();
  expect(screen.getAllByText("0")).toHaveLength(2);
  expect(screen.getByText("Nothing needs a decision.")).toBeVisible();
});

it("shows no tiles on Dates ahead and Everything published", async () => {
  const fetchMock = vi.fn((input: string | URL | Request) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url === "/admin/api/radar?tab=ahead&page=1") {
      return Promise.resolve(new Response(JSON.stringify(radarAhead)));
    }
    if (url === "/admin/api/radar?tab=all&page=1") {
      return Promise.resolve(new Response(JSON.stringify(radarAll)));
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  expect(screen.getByText("Published this month")).toBeVisible();

  fireEvent.click(screen.getByRole("tab", { name: "Dates ahead" }));
  await screen.findByText("Add AMFI’s 31 December large, mid and small cap list");
  expect(screen.queryByText("Published this month")).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole("tab", { name: "Everything published" }));
  await screen.findByText("Master Circular for Debenture Trustees");
  expect(screen.queryByText("Published this month")).not.toBeInTheDocument();
});

it("asks the server for the chosen tab", async () => {
  const fetchMock = vi.fn(() => Promise.resolve(new Response(JSON.stringify(radarAhead))));
  vi.stubGlobal("fetch", fetchMock);

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("tab", { name: "Dates ahead" }));

  await waitFor(() => {
    expect(fetchMock).toHaveBeenCalledWith(
      "/admin/api/radar?tab=ahead&page=1",
      expect.objectContaining({ credentials: "same-origin" }),
    );
  });
  expect(await screen.findByText("Common Advertisement Code in force")).toBeVisible();
});

it("shows Emailed, Matched and No match", async () => {
  const mixedAll: RadarList = {
    ...radarAll,
    rows: [
      radarAll.rows[0],
      {
        ...radarAll.rows[1],
        emailed: false,
        matched: true,
      },
      radarAll.rows[4],
    ],
    total: 3,
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(mixedAll)))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("tab", { name: "Everything published" }));

  expect(await screen.findByText("Emailed")).toBeVisible();
  expect(screen.getByText("Matched")).toBeVisible();
  expect(screen.getByText("No match")).toBeVisible();
});

it("cuts a long note and keeps a very long title readable", async () => {
  const longTitle = "Very long regulatory circular title ".repeat(6).trim();
  const longNote = "A".repeat(75);
  const longAll: RadarList = {
    ...radarAll,
    rows: [
      {
        ...radarAll.rows[0],
        title: longTitle,
        status: "noted",
        note: longNote,
      },
    ],
    total: 1,
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(longAll)))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("tab", { name: "Everything published" }));

  expect(await screen.findByRole("button", { name: longTitle })).toBeVisible();
  expect(screen.getByText(`Noted: ${"A".repeat(60)}…`)).toBeVisible();
});

it("shows the error and keeps the tabs", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response("error", { status: 500 }))),
  );

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("tab", { name: "Action" }));

  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("Rule radar could not be loaded. Try again.");
  expect(screen.getByRole("tablist", { name: copy.tabsAriaLabel })).toBeVisible();
});

it("loads more rows on Everything published", async () => {
  const page1: RadarList = {
    ...radarAll,
    rows: radarAll.rows.slice(0, 3),
    total: 5,
    page: 1,
    page_size: 3,
  };
  const page2: RadarList = {
    ...radarAll,
    rows: radarAll.rows.slice(3, 5),
    total: 5,
    page: 2,
    page_size: 3,
  };
  const fetchMock = vi.fn((input: string | URL | Request) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url === "/admin/api/radar?tab=all&page=1") {
      return Promise.resolve(new Response(JSON.stringify(page1)));
    }
    if (url === "/admin/api/radar?tab=all&page=2") {
      return Promise.resolve(new Response(JSON.stringify(page2)));
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  render(<RadarPage me={radarOwner} initialData={radarDecision} />);
  fireEvent.click(screen.getByRole("tab", { name: "Everything published" }));

  const showMore = await screen.findByRole("button", { name: "Show more" });
  expect(screen.queryByText("Master Circular for Debenture Trustees")).not.toBeInTheDocument();

  fireEvent.click(showMore);
  expect(await screen.findByText("Master Circular for Debenture Trustees")).toBeVisible();
  expect(screen.queryByRole("button", { name: "Show more" })).not.toBeInTheDocument();
});

it("offers Show more when more than one page needs a decision", async () => {
  const second = { ...radarDecision, page: 2, total: 4, rows: [{ ...radarDecision.rows[0], id: 99, title: "Fourth rule" }] };
  const fetchMock = vi.fn(() => Promise.resolve(new Response(JSON.stringify(second))));
  vi.stubGlobal("fetch", fetchMock);
  render(<RadarPage me={radarOwner} initialData={{ ...radarDecision, total: 4 }} />);
  fireEvent.click(screen.getByRole("button", { name: "Show more" }));
  expect(await screen.findByText("Fourth rule")).toBeVisible();
  expect(screen.getByText(radarDecision.rows[0].title)).toBeVisible();
  expect(screen.queryByRole("button", { name: "Show more" })).not.toBeInTheDocument();
});

it("ignores a late Show more reply after a change of tab", async () => {
  let answer: (reply: Response) => void = () => {};
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string) =>
      String(input).includes("tab=action")
        ? Promise.resolve(new Response(JSON.stringify(radarQuiet)))
        : new Promise<Response>((resolve) => {
            answer = resolve;
          }),
    ),
  );
  render(<RadarPage me={radarOwner} initialData={{ ...radarDecision, total: 4 }} />);
  fireEvent.click(screen.getByRole("button", { name: "Show more" }));
  fireEvent.click(screen.getByRole("tab", { name: "Action" }));
  expect(await screen.findByText(copy.empty.action)).toBeVisible();
  await act(async () => answer(new Response(JSON.stringify({ ...radarDecision, page: 2, total: 4 }))));
  expect(screen.getByText(copy.empty.action)).toBeVisible();
});

it("shows the menu entry with its count only with radar.view", () => {
  const noRadarMe: AdminMe = {
    ...radarOps,
    permissions: ["today.view"],
    counts: { radar: 3 },
  };
  const { rerender } = render(
    <MemoryRouter initialEntries={["/admin"]}>
      <AdminSidebar me={noRadarMe} onSignOut={() => {}} />
    </MemoryRouter>,
  );
  expect(screen.queryByText("Rule radar")).not.toBeInTheDocument();

  rerender(
    <MemoryRouter initialEntries={["/admin/radar"]}>
      <AdminSidebar me={radarOps} onSignOut={() => {}} />
    </MemoryRouter>,
  );
  const link = screen.getByRole("link", { name: /Rule radar/ });
  expect(link).toBeVisible();
  expect(within(link).getByText("3")).toBeVisible();
});

it("shows markup in a title as text", () => {
  const xssTitle = '<img src=x onerror="alert(1)"><b>Bold</b>';
  const xssData: RadarList = {
    ...radarDecision,
    rows: [
      {
        ...radarDecision.rows[0],
        title: xssTitle,
      },
    ],
  };

  render(<RadarPage me={radarOwner} initialData={xssData} />);
  const btn = screen.getByRole("button", { name: xssTitle });
  expect(btn).toBeVisible();
  expect(btn.querySelector("img")).toBeNull();
  expect(btn.querySelector("b")).toBeNull();
});
