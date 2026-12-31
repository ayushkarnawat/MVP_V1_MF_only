import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../lib/apiClient";
import { TopBar } from "../../../shell/layout/TopBar";
import { ImportContext, ScopeContext } from "../../../shell/scope/ScopeContext";
import * as jobsApi from "../jobsApi";
import * as miraApi from "../miraApi";
import { MiraProvider } from "../MiraProvider";
import * as readWorker from "../pictures/readWorker";
import type { Job, MiraStatus, Turn } from "../types";

vi.mock("../../notifications/useNotifications", () => ({
  useNotifications: () => ({
    items: [],
    unread: 0,
    status: "ready",
    markRead: vi.fn(),
    markAllRead: vi.fn(),
    reload: vi.fn(),
  }),
}));

vi.mock("../../auth/AuthContext", () => ({
  useAuth: () => ({ me: { user_id: "u-1" } }),
  useOptionalAuth: () => ({ me: { user_id: "u-1" } }),
}));

const ENABLED_STATUS: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-01",
    mira_journal: "2026-12-01",
    mira_vault: "2026-12-01",
    mira_voice: null,
    mira_pictures: "2026-12-01",
    mira_training: null,
  },
  suggestions: false,
  voice: false,
  pictures: true,
  questions_left: 60, saved_chats_days: null, remember_facts: true, offer: [],
  popup: false,
  name: "Rohan",
};

function makeJob(overrides: Partial<Job> = {}): Job {
  return {
    id: "job-1",
    kind: "statement",
    status: "ready",
    title: "CAMS statement",
    person: "Rohan",
    steps: [{ label: "14 are new, in 3 funds", mark: "ok" }],
    fields: [],
    papers: [],
    blocks: [],
    needs: null,
    toast: "14 transactions added for Rohan",
    can_undo: true,
    ...overrides,
  };
}

function renderWithProvider(initialSearch = "") {
  return render(
    <MemoryRouter initialEntries={[`/home${initialSearch}`]}>
      <ScopeContext.Provider
        value={{
          viewMode: "aggregate",
          memberId: null,
          members: [{ id: "m1", name: "Rohan" }],
          selectedMember: undefined,
          scopeKey: "aggregate",
          setMember: vi.fn(),
          setAggregate: vi.fn(),
          refreshMembers: vi.fn(),
        }}
      >
        <ImportContext.Provider value={{ openImport: vi.fn() }}>
          <MiraProvider>
            <TopBar />
          </MiraProvider>
        </ImportContext.Provider>
      </ScopeContext.Provider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(ENABLED_STATUS);
  vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
  vi.spyOn(jobsApi, "listJobs").mockResolvedValue([]);
  // One picture is first tried as an order screen; here it never is one.
  vi.spyOn(miraApi, "orderCheck").mockRejectedValue(new ApiError(404, { code: "not_found", message: "" }));
});

afterEach(() => {
  cleanup();
  Reflect.deleteProperty(window, "caches");
  vi.useRealTimers();
});

describe("3f2 integration: MiraProvider jobs and pictures", () => {
  it("Yes in an answer shows done and the toast", async () => {
    const readyJob = makeJob({ id: "job-ans", status: "ready" });
    const doneJob = makeJob({
      id: "job-ans",
      status: "done",
      blocks: [{ type: "figure", value: "Done", tone: "up", plain: "Done" }],
    });
    const turn: Turn = {
      id: "t-job",
      thread_id: "th-1",
      language: "en",
      question: "Upload statement",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [{ type: "action", plain: "", job: readyJob }],
    };
    vi.spyOn(miraApi, "askMira").mockResolvedValue(turn);
    vi.spyOn(jobsApi, "confirmJob").mockResolvedValue(doneJob);

    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    const input = await screen.findByLabelText("Ask Mira");
    fireEvent.change(input, { target: { value: "Upload statement" } });
    fireEvent.submit(input.closest("form")!);

    // The question "Was this useful?" has a Yes of its own.
    const card = (await screen.findByText("14 are new, in 3 funds")).closest<HTMLElement>(".mira-aa")!;
    fireEvent.click(within(card).getByRole("button", { name: "Yes" }));

    expect(await screen.findByText("Done")).toBeInTheDocument();
    expect(await screen.findByText("14 transactions added for Rohan")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Undo" })).toHaveLength(2);   // on the card and in the toast
  });

  it("one file dropped shows a card in a mira-turn", async () => {
    vi.spyOn(jobsApi, "createJob").mockResolvedValue(makeJob({ id: "job-drop" }));

    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    await screen.findByRole("complementary", { name: "Mira panel" });

    const file = new File(["pdf"], "cams.pdf", { type: "application/pdf" });
    fireEvent.drop(window, { dataTransfer: { files: [file] } });

    expect(await screen.findByText("14 are new, in 3 funds")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Yes" })).toBeInTheDocument();
  });

  it("reading -> ready transitions without a tap", async () => {
    vi.useFakeTimers();
    vi.spyOn(jobsApi, "createJob").mockResolvedValue(
      makeJob({ id: "job-poll", status: "reading", steps: [{ label: "Reading file", mark: "ok" }] }),
    );
    const getSpy = vi.spyOn(jobsApi, "getJob").mockResolvedValue(
      makeJob({ id: "job-poll", status: "ready", steps: [{ label: "Ready to add", mark: "ok" }] }),
    );

    renderWithProvider();
    await act(async () => {
      await Promise.resolve();
    });
    const door = screen.getByRole("button", { name: /Ask Mira/ });
    fireEvent.click(door);
    await act(async () => {
      await Promise.resolve();
    });

    const input = screen.getByLabelText("Add a picture") as HTMLInputElement;
    const pdf = new File(["pdf"], "cams.pdf", { type: "application/pdf" });
    await act(async () => {
      fireEvent.change(input, { target: { files: [pdf] } });
      await Promise.resolve();
    });

    expect(screen.getByText("Reading file")).toBeInTheDocument();

    await act(async () => {
      vi.advanceTimersByTime(2100);
      await Promise.resolve();
      await Promise.resolve();
    });

    expect(getSpy).toHaveBeenCalledWith("job-poll", expect.any(AbortSignal));
    expect(screen.getByText("Ready to add")).toBeInTheDocument();
  });

  it("a picture sends no file when read on device", async () => {
    const readSpy = vi
      .spyOn(readWorker, "readPictureOnDevice")
      .mockResolvedValue([{ text: "Alpha Flexi Cap ₹2,00,000", box: [[0, 0]], confidence: 0.95 }]);
    const createSpy = vi.spyOn(jobsApi, "createJob").mockResolvedValue(makeJob({ id: "job-pic" }));

    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    const fileInput = (await screen.findByLabelText("Add a picture")) as HTMLInputElement;
    const img = new File(["png"], "order.png", { type: "image/png" });
    fireEvent.change(fileInput, { target: { files: [img] } });

    await waitFor(() => expect(readSpy).toHaveBeenCalledWith(img));
    await waitFor(() => expect(createSpy).toHaveBeenCalledTimes(1));
    expect(createSpy.mock.calls[0][0].files).toBeUndefined();
    expect(createSpy.mock.calls[0][0].rows).toEqual([
      { text: "Alpha Flexi Cap ₹2,00,000", box: [[0, 0]], confidence: 0.95, picture: 0 },
    ]);
    expect(await screen.findByText("Read on this device")).toBeInTheDocument();
  });

  it("a refused reading asks first before sending the picture", async () => {
    vi.spyOn(readWorker, "readPictureOnDevice").mockRejectedValue(new Error("OCR failed"));
    const createSpy = vi.spyOn(jobsApi, "createJob").mockResolvedValue(makeJob({ id: "job-srv" }));

    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    const fileInput = (await screen.findByLabelText("Add a picture")) as HTMLInputElement;
    const img = new File(["png"], "order.png", { type: "image/png" });
    fireEvent.change(fileInput, { target: { files: [img] } });

    expect(
      await screen.findByText("I cannot read pictures on this device. Send this picture to the server to read it?"),
    ).toBeInTheDocument();
    expect(createSpy).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Send picture" }));
    await waitFor(() => expect(createSpy).toHaveBeenCalledWith({ files: [img] }));
  });

  it("a 21 MB file is rejected before starting", async () => {
    const createSpy = vi.spyOn(jobsApi, "createJob");
    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    await screen.findByRole("complementary", { name: "Mira panel" });

    const big = new File(["x"], "huge.pdf", { type: "application/pdf" });
    Object.defineProperty(big, "size", { value: 21 * 1024 * 1024 });
    fireEvent.drop(window, { dataTransfer: { files: [big] } });

    expect(await screen.findByText("A file can be at most 20 MB.")).toBeInTheDocument();
    expect(createSpy).not.toHaveBeenCalled();
  });

  it("the shared file stays in the cache after an error", async () => {
    const deleteSpy = vi.fn().mockResolvedValue(true);
    const fakeReq = "https://app.unifolio.in/share/1";
    const fakeRes = { blob: async () => new Blob(["pdf"], { type: "application/pdf" }), headers: new Headers({ "X-Mira-Filename": "shared.pdf", "X-Mira-Account": "u-1" }) };
    const fakeCache = {
      keys: vi.fn().mockResolvedValue([fakeReq]),
      match: vi.fn().mockResolvedValue(fakeRes),
      delete: deleteSpy,
    };
    Object.defineProperty(window, "caches", {
      configurable: true,
      value: { open: vi.fn().mockResolvedValue(fakeCache) },
    });
    window.history.replaceState(null, "", "/home?mira-share=1");

    vi.spyOn(jobsApi, "createJob").mockRejectedValue(
      new ApiError(500, { code: "error", message: "Server busy" }),
    );

    renderWithProvider("?mira-share=1");

    expect(await screen.findByText("Server busy")).toBeInTheDocument();
    expect(deleteSpy).not.toHaveBeenCalled();
  });

  const openWithInput = async () => {
    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    return (await screen.findByLabelText("Add a picture")) as HTMLInputElement;
  };
  const IMG = new File(["png"], "order.png", { type: "image/png" });
  const PDF = new File(["pdf"], "cams.pdf", { type: "application/pdf" });

  it("a server error after a good reading never offers to send the picture itself", async () => {
    vi.spyOn(readWorker, "readPictureOnDevice").mockResolvedValue([{ text: "PAN hidden" }]);
    vi.spyOn(jobsApi, "createJob").mockRejectedValue(new ApiError(429, { code: "limit_reached", message: "That is all for today." }));
    fireEvent.change(await openWithInput(), { target: { files: [IMG] } });
    expect(await screen.findByText("That is all for today.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Send picture" })).toBeNull();
  });

  it("the first picture shows the published permission, and is read only after the yes", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...ENABLED_STATUS, pictures: false, offer: ["mira_pictures"] });
    vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue([
      { key: "mira_pictures", version: "4", title: "Mira may read a picture you choose", body: "It is read on your own device." },
    ]);
    const putConsent = vi.spyOn(miraApi, "putConsent").mockResolvedValue(ENABLED_STATUS);
    const readSpy = vi.spyOn(readWorker, "readPictureOnDevice").mockResolvedValue([{ text: "Alpha" }]);
    const createSpy = vi.spyOn(jobsApi, "createJob").mockResolvedValue(makeJob({ id: "job-first" }));
    fireEvent.change(await openWithInput(), { target: { files: [IMG] } });

    expect(await screen.findByText("It is read on your own device.")).toBeInTheDocument();
    expect(readSpy).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Agree" }));
    await waitFor(() => expect(createSpy).toHaveBeenCalledWith({ rows: [{ text: "Alpha", picture: 0 }] }));
    expect(putConsent).toHaveBeenCalledWith("mira_pictures", true, "4");
  });

  it("no to the picture still takes the PDF beside it", async () => {
    vi.spyOn(readWorker, "readPictureOnDevice").mockRejectedValue(new Error("no reader"));
    const createSpy = vi.spyOn(jobsApi, "createJob").mockResolvedValue(makeJob({ id: "job-pdf" }));
    fireEvent.change(await openWithInput(), { target: { files: [IMG, PDF] } });
    await screen.findByText(/I cannot read pictures on this device/);
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(createSpy).toHaveBeenCalledWith({ files: [PDF] }));
  });

  it("choosing the same file twice makes one job", async () => {
    let finish!: (job: Job) => void;
    const createSpy = vi.spyOn(jobsApi, "createJob").mockReturnValue(new Promise(res => { finish = res; }));
    const input = await openWithInput();
    fireEvent.change(input, { target: { files: [PDF] } });
    expect(await screen.findByText("Reading your files…")).toBeInTheDocument();
    fireEvent.change(input, { target: { files: [PDF] } });
    await act(async () => { finish(makeJob({ id: "job-once" })); });
    expect(createSpy).toHaveBeenCalledTimes(1);
  });

  it("a drop before the permission sends nothing", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...ENABLED_STATUS, consent: { ...ENABLED_STATUS.consent, mira: null } });
    vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue([]);
    const createSpy = vi.spyOn(jobsApi, "createJob");
    renderWithProvider();
    fireEvent.click(await screen.findByRole("button", { name: /Ask Mira/ }));
    await screen.findByRole("button", { name: "Agree and start" });
    fireEvent.drop(window, { dataTransfer: { files: [PDF] } });
    expect(createSpy).not.toHaveBeenCalled();
  });
});
