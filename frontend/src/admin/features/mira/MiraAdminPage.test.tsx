import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ownerMe from "../../fixtures/wire/admin_me.json";
import type { AdminMe } from "../../lib/adminTypes";
import { MiraAdminPage } from "./MiraAdminPage";
import type { MiraAdminOverview, MiraSuggestionMonth } from "./miraAdminApi";

const ADMIN_ME: AdminMe = {
  ...(ownerMe as AdminMe),
  permissions: [...(ownerMe as AdminMe).permissions, "mira.view", "mira.manage"],
};

const OVERVIEW: MiraAdminOverview = {
  switches: [
    { key: "staff_only", label: "Mira, staff only", on: true },
    { key: "ai_model", label: "AI model", on: false },
  ],
  tiles: [
    { label: "Questions", value: 184 },
    { label: "Answered by rules", value: "71%" },
  ],
  topics: [
    { label: "Why my total changed", count: 52, helpful: 92, note: "None reported" },
    { label: "Tax and sales", count: "under 5", helpful: null, note: "None reported" },
  ],
  needs: [
    { title: "Explainer due for review", detail: "Tax on debt funds", href: "/admin/content" },
  ],
  health: [
    { label: "Last test run", value: "989 of 1,000", ok: true },
    { label: "AI model", value: "Loaded, switched off", ok: false },
  ],
  limits: { questions_a_day: 60, characters: 500 },
  testers: [
    { id: "acc-1", label: "Tester One", on: true },
    { id: "acc-2", label: "Tester Two", on: false },
  ],
};

const SUGGESTIONS: MiraSuggestionMonth[] = [
  { month: "2026-12", shown: 12, makes_sense: 9, does_not: 1, ahead: 1, behind: 0, waiting: 1 },
];

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("MiraAdminPage", () => {
  it('admin shows "under 5" as text', () => {
    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );
    expect(screen.getByText("under 5")).toBeInTheDocument();
  });

  it("testers are chosen from a list, never typed as an email", () => {
    const { container } = render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );
    expect(screen.getByLabelText("Tester One")).toHaveAttribute("type", "checkbox");
    expect(screen.getByLabelText("Tester Two")).toHaveAttribute("type", "checkbox");
    expect(container.querySelector('input[type="email"]')).toBeNull();
    expect(container.querySelector('input[type="text"]')).toBeNull();
  });

  it("a failed save puts the switch back", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ detail: "Could not change switch" }), { status: 500 })));

    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );

    const modelSwitch = screen.getByTestId("mira-switch-ai_model");
    expect(modelSwitch).toHaveAttribute("aria-checked", "false");

    fireEvent.click(modelSwitch);
    const dialog = screen.getByRole("dialog", { name: "Turn this on?" });
    expect(dialog).toBeInTheDocument();
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "Enable for test" } });
    fireEvent.click(screen.getByRole("button", { name: "Turn on" }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Could not change switch"));
    expect(modelSwitch).toHaveAttribute("aria-checked", "false");
  });

  it("loads suggestions record in the second tab", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(SUGGESTIONS))));

    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("tab", { name: "Suggestions" }));
    expect(await screen.findByText("2026-12")).toBeInTheDocument();
  });

  it("tester search accepts digits only and asks 300 ms after the last key", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn(async (_url: string) => new Response(JSON.stringify({ ...OVERVIEW, testers: [{ id: "acc-9", label: "Asha ••34", on: false }] })));
    vi.stubGlobal("fetch", fetchMock);

    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );

    const input = screen.getByLabelText("Last digits of the phone");
    fireEvent.change(input, { target: { value: "12ab34cd" } });
    expect(input).toHaveValue("1234");

    await act(() => vi.advanceTimersByTimeAsync(299));
    expect(fetchMock).not.toHaveBeenCalled();

    await act(() => vi.advanceTimersByTimeAsync(1));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe("/admin/api/mira?q=1234");
    expect(window.location.search).toBe("");
    expect(screen.getByLabelText("Asha ••34")).toBeInTheDocument();
  });

  it("fewer than four digits shows the normal list without querying", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText("Last digits of the phone"), { target: { value: "123" } });
    await act(() => vi.advanceTimersByTimeAsync(500));

    expect(fetchMock).not.toHaveBeenCalled();
    expect(screen.getByLabelText("Tester One")).toBeInTheDocument();
    expect(screen.getByLabelText("Tester Two")).toBeInTheDocument();
  });

  it("drops a late answer for an older phone entry and shows empty message when nothing matches", async () => {
    vi.useFakeTimers();
    let resolveFirst!: (res: Response) => void;
    let resolveSecond!: (res: Response) => void;
    const fetchMock = vi.fn()
      .mockImplementationOnce(() => new Promise<Response>(r => { resolveFirst = r; }))
      .mockImplementationOnce(() => new Promise<Response>(r => { resolveSecond = r; }));
    vi.stubGlobal("fetch", fetchMock);

    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );

    const input = screen.getByLabelText("Last digits of the phone");
    fireEvent.change(input, { target: { value: "1111" } });
    await act(() => vi.advanceTimersByTimeAsync(300));

    fireEvent.change(input, { target: { value: "2222" } });
    await act(() => vi.advanceTimersByTimeAsync(300));

    await act(async () => {
      resolveSecond(new Response(JSON.stringify({ ...OVERVIEW, testers: [] })));
    });
    expect(screen.getByText("No account with these digits.")).toBeInTheDocument();

    await act(async () => {
      resolveFirst(new Response(JSON.stringify({ ...OVERVIEW, testers: [{ id: "acc-old", label: "Late ••11", on: false }] })));
    });
    expect(screen.queryByLabelText("Late ••11")).toBeNull();
    expect(screen.getByText("No account with these digits.")).toBeInTheDocument();
  });

  it("a tester switched on stays visible after the phone field is emptied", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({
      ...OVERVIEW,
      testers: [{ id: "acc-3", label: "Asha ••76", on: false }],
    })));
    vi.stubGlobal("fetch", fetchMock);

    render(
      <MemoryRouter>
        <MiraAdminPage me={ADMIN_ME} initialData={OVERVIEW} />
      </MemoryRouter>,
    );

    const input = screen.getByLabelText("Last digits of the phone");
    fireEvent.change(input, { target: { value: "9876" } });
    await act(() => vi.advanceTimersByTimeAsync(300));

    const found = screen.getByLabelText("Asha ••76");
    fireEvent.click(found);
    expect(found).toBeChecked();

    fireEvent.change(input, { target: { value: "" } });
    expect(screen.getByLabelText("Tester One")).toBeInTheDocument();
    expect(screen.getByLabelText("Asha ••76")).toBeChecked();
  });
});
