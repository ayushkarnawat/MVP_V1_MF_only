import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import { AuthProvider } from "../auth/AuthContext";
import * as authApi from "../auth/api";
import * as authSession from "../auth/session";
import { BriefingCard } from "./BriefingCard";
import { Chart } from "./blocks/Chart";
import { MIRA_COPY } from "./copy";
import * as jobsApi from "./jobsApi";
import { JobCard } from "./jobs/JobCard";
import { useJobActions } from "./jobs/useJobActions";
import * as livesApi from "./livesApi";
import { LivesView } from "./lives/LivesView";
import * as miraApi from "./miraApi";
import { MiraErrorBoundary } from "./MiraErrorBoundary";
import { MiraProvider, useMira } from "./MiraProvider";
import { CheckTable } from "./pictures/CheckTable";
import * as readWorker from "./pictures/readWorker";
import { MiraSettings } from "./settings/MiraSettings";
import { OrderCheck } from "./sheets/OrderCheck";
import type { Job, MiraStatus, Point, Turn, WideSheet } from "./types";
import { VoiceChat } from "./voice/VoiceChat";

vi.mock("../notifications/useNotifications", () => ({
  useNotifications: () => ({
    items: [],
    unread: 0,
    status: "ready",
    markRead: vi.fn(),
    markAllRead: vi.fn(),
    reload: vi.fn(),
  }),
}));

const SCOPE: ScopeValue = {
  viewMode: "aggregate",
  memberId: null,
  members: [{ id: "m1", name: "Asha", profile: { id: "m1", name: "Asha", relationship: "self" } as unknown as ScopeValue["members"][0]["profile"] }],
  scopeKey: "family",
  setMember: vi.fn(),
  setAggregate: vi.fn(),
  refreshMembers: vi.fn(),
};

const STATUS_ON: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-01",
    mira_journal: "2026-12-01",
    mira_vault: "2026-12-01",
    mira_voice: "2026-12-01",
    mira_pictures: "2026-12-01",
    mira_training: null,
  },
  suggestions: false,
  voice: true,
  pictures: true,
  questions_left: 60,
  saved_chats_days: 90,
  remember_facts: true,
  offer: [],
  popup: false,
  name: "Asha",
};

function makeCacheStorage(initial: Record<string, Map<string, Response>> = {}) {
  const stores = new Map<string, Map<string, Response>>();
  for (const [k, v] of Object.entries(initial)) stores.set(k, v);
  return {
    open: vi.fn(async (name: string) => {
      let map = stores.get(name);
      if (!map) {
        map = new Map<string, Response>();
        stores.set(name, map);
      }
      return {
        keys: vi.fn(async () => [...map!.keys()].map(u => new Request(u.startsWith("/") ? `https://example.test${u}` : u))),
        match: vi.fn(async (req: RequestInfo | URL) => {
          const raw = typeof req === "string" ? req : req instanceof URL ? req.href : req.url;
          const path = raw.replace(/^https?:\/\/[^/]+/, "");
          return map!.get(path) ?? map!.get(raw);
        }),
        put: vi.fn(async (req: RequestInfo | URL, res: Response) => {
          const raw = typeof req === "string" ? req : req instanceof URL ? req.href : req.url;
          const path = raw.replace(/^https?:\/\/[^/]+/, "");
          map!.set(path, res);
        }),
        delete: vi.fn(async (req: RequestInfo | URL) => {
          const raw = typeof req === "string" ? req : req instanceof URL ? req.href : req.url;
          const path = raw.replace(/^https?:\/\/[^/]+/, "");
          return map!.delete(path);
        }),
      };
    }),
    delete: vi.fn(async (name: string) => stores.delete(name)),
    stores,
  };
}

describe("Run 7e review corrections", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    document.head.querySelectorAll('link[rel="manifest"]').forEach(el => el.remove());
  });

  it("1a: renders circle range bar and line chart when server sends y2: null", () => {
    const serverPoints = [
      { x: "2026-10-01", y: "range", y2: null, label: null, tone: null, amount: null },
      { x: "2026-10-15", y: "range", y2: null, label: null, tone: null, amount: null },
    ] as unknown as Point[];

    const { container } = render(<Chart chart="line" points={serverPoints} plain="Oct 1 to Oct 15" />);
    expect(container.querySelector(".mira-rg")).toBeInTheDocument();

    const linePoints = [
      { x: "Oct 1", y: "100", y2: null, label: null, tone: null, amount: null },
      { x: "Oct 15", y: "120", y2: null, label: null, tone: null, amount: null },
    ] as unknown as Point[];
    const { container: lineContainer } = render(<Chart chart="line" points={linePoints} plain="Line" />);
    expect(lineContainer.querySelectorAll("path")).toHaveLength(1);
  });

  it("1b: error boundary catches render throws with couldn't finish and New chat", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    function Boom(): never {
      throw new Error("render boom");
    }
    const onReset = vi.fn();
    render(
      <MiraErrorBoundary
        fallback={reset => (
          <div>
            <p>{MIRA_COPY.en.streamFailedText}</p>
            <button type="button" onClick={() => { onReset(); reset(); }}>{MIRA_COPY.en.newChat}</button>
          </div>
        )}
      >
        <Boom />
      </MiraErrorBoundary>,
    );
    expect(screen.getByText(MIRA_COPY.en.streamFailedText)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: MIRA_COPY.en.newChat })).toBeInTheDocument();
    spy.mockRestore();
  });

  it("2: enables Yes when server marks job ready even if optional fields have value: null", () => {
    const serverJob: Job = {
      id: "j-rem-1",
      kind: "reminder",
      status: "ready",
      title: "Renew locker",
      person: null,
      steps: [],
      fields: [
        { key: "when", label: "Date", value: "2027-03-15", kind: "date", options: undefined, unsure: false },
        { key: "member_id", label: "Person", value: null, kind: "person", options: [], unsure: false },
        { key: "tax_year", label: "Tax year", value: null, kind: "text", options: undefined, unsure: false },
      ],
      papers: [],
      blocks: [],
      needs: null,
      toast: null,
      can_undo: false,
    };

    let result: ReturnType<typeof useJobActions> | null = null;
    function Probe({ job }: { job: Job }) {
      result = useJobActions({ job });
      return null;
    }
    render(<Probe job={serverJob} />);
    expect(result!.hasMissing).toBe(false);
    expect(result!.canConfirm).toBe(true);
  });

  it("3: edits only the cell named by open_cells and sends its field to PATCH /mira/jobs/{id}", async () => {
    const serverJob: Job = {
      id: "j-hold-1",
      kind: "holdings",
      status: "needs",
      title: "Holdings",
      person: null,
      steps: [],
      fields: [],
      papers: [],
      blocks: [
        {
          type: "rows",
          style: "table",
          plain: "Holdings table",
          head: ["Fund", "Units", "Value"],
          rows: [
            {
              label: "Alpha Fund",
              cells: ["88.140", "52900.00"],
              warn: true,
              field: "row_0_value",
              open_cells: [{ cell: 1, field: "row_0_value" }],
            },
          ],
        },
      ],
      needs: null,
      toast: null,
      can_undo: false,
    };

    const patchSpy = vi.spyOn(jobsApi, "patchJob").mockResolvedValue({ ...serverJob, status: "ready" });
    render(<JobCard job={serverJob} />);

    expect(screen.queryByRole("button", { name: "88.140" })).toBeNull();
    const valBtn = screen.getByRole("button", { name: "52900.00" });
    fireEvent.click(valBtn);
    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "53000" } });
    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.confirmCell }));

    await waitFor(() => expect(patchSpy).toHaveBeenCalledWith("j-hold-1", { fields: { row_0_value: "53000" } }));
  });

  it("3b: when open_cells is null, edits old field only for 1-cell rows and nothing for multi-cell rows", () => {
    const multiCellRows = [
      { label: "Multi", cells: ["88.140", "52900.00"], warn: true, field: "row_0_value", open_cells: null },
      { label: "Single", cells: ["52900.00"], warn: true, field: "row_1_value", open_cells: null },
    ];
    render(<CheckTable rows={multiCellRows} />);
    expect(screen.queryByRole("button", { name: "88.140" })).toBeNull();
    expect(screen.queryByRole("button", { name: "52900.00" })).toHaveTextContent("52900.00");
  });

  it("4: when Mira is off, MiraSettings calls /mira/kept and shows take back + delete everything when kept", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockRejectedValue(new ApiError(404, { code: "not_found" }));
    const keptSpy = vi.spyOn(miraApi, "getMiraKept").mockResolvedValue({ consent: true, data: true });

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <MiraSettings />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    await waitFor(() => expect(keptSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByRole("button", { name: MIRA_COPY.en.stopUsingMira })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: MIRA_COPY.en.deleteEverything })).toBeInTheDocument();
  });

  it("5: retries once without thread_id on not_found", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_ON);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(jobsApi, "listJobs").mockResolvedValue([]);

    const askSpy = vi
      .spyOn(miraApi, "askMira")
      .mockResolvedValueOnce({
        id: "t1",
        thread_id: "th-old",
        language: "en",
        question: "Q1",
        route: "pattern",
        chips: [],
        blocks: [{ type: "sentence", text: "A1", plain: "A1" }],
        highlight: null,
        test_version: false,
      })
      .mockRejectedValueOnce(new ApiError(404, { code: "not_found", message: "I couldn't find that" }))
      .mockResolvedValueOnce({
        id: "t2",
        thread_id: "th-new",
        language: "en",
        question: "Q2",
        route: "pattern",
        chips: [],
        blocks: [{ type: "sentence", text: "A2", plain: "A2" }],
        highlight: null,
        test_version: false,
      });

    function Harness() {
      const { openMira } = useMira();
      return (
        <>
          <button type="button" onClick={() => openMira({ ask: "Q1" })}>ask1</button>
          <button type="button" onClick={() => openMira({ ask: "Q2" })}>ask2</button>
        </>
      );
    }

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <Harness />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByText("ask1"));
    expect((await screen.findAllByText("A1")).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByText("ask2"));
    expect((await screen.findAllByText("A2")).length).toBeGreaterThan(0);
    expect(askSpy).toHaveBeenLastCalledWith(expect.objectContaining({ text: "Q2", thread_id: undefined }), expect.any(Object));
  });

  it("6: clears mira-share cache on session expiry", async () => {
    const cacheStorage = makeCacheStorage({
      "mira-share": new Map([
        ["/__mira-share/0", new Response("pdf", { headers: { "X-Mira-Filename": "a.pdf", "X-Mira-Account": "user-A" } })],
      ]),
    });
    vi.stubGlobal("caches", cacheStorage);
    vi.spyOn(authSession, "getToken").mockReturnValue("tok");
    vi.spyOn(authSession, "clearToken").mockImplementation(() => {});
    vi.spyOn(authApi, "getMe").mockRejectedValue(new Error("expired"));

    render(
      <AuthProvider>
        <div>child</div>
      </AuthProvider>,
    );

    await waitFor(() => expect(cacheStorage.delete).toHaveBeenCalledWith("mira-share"));
  });

  it.each([["of another account", { "X-Mira-Account": "user-A" }], ["without an account", {}]])("6b: shared files %s are dropped and never sent", async (_what, mark) => {
    const cacheStorage = makeCacheStorage({
      "mira-share": new Map([["/__mira-share/0", new Response("pdf", { headers: { "X-Mira-Filename": "a.pdf", ...(mark as Record<string, string>) } })]]),
    });
    vi.stubGlobal("caches", cacheStorage);
    vi.spyOn(authSession, "getToken").mockReturnValue("tok");
    vi.spyOn(authApi, "getMe").mockResolvedValue({ user_id: "user-B" } as Awaited<ReturnType<typeof authApi.getMe>>);
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_ON);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(jobsApi, "listJobs").mockResolvedValue([]);
    const createSpy = vi.spyOn(jobsApi, "createJob");

    function Harness() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira()}>open</button>;
    }
    render(
      <AuthProvider>
        <MemoryRouter>
          <ScopeContext.Provider value={SCOPE}>
            <MiraProvider><Harness /></MiraProvider>
          </ScopeContext.Provider>
        </MemoryRouter>
      </AuthProvider>,
    );
    await waitFor(() => expect(cacheStorage.stores.has("mira-share-meta")).toBe(true));
    fireEvent.click(screen.getByText("open"));
    await waitFor(() => expect(cacheStorage.delete).toHaveBeenCalledWith("mira-share"));
    expect(createSpy).not.toHaveBeenCalled();
  });

  it("7: links manifest.webmanifest only when Mira is enabled and consented", async () => {
    const statusSpy = vi.spyOn(miraApi, "getMiraStatus").mockRejectedValue(new ApiError(404, { code: "not_found" }));
    const { unmount } = render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <div />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );
    await waitFor(() => expect(statusSpy).toHaveBeenCalled());
    expect(document.head.querySelector('link[rel="manifest"]')).toBeNull();
    unmount();

    statusSpy.mockResolvedValue(STATUS_ON);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <div />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );
    await waitFor(() => expect(document.head.querySelector('link[rel="manifest"]')).not.toBeNull());
  });

  it("8: saying not now to mira_pictures consent still takes the PDFs beside them", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({
      ...STATUS_ON,
      pictures: false,
      consent: { ...STATUS_ON.consent, mira_pictures: null },
      offer: ["mira_pictures"],
    });
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue([
      { key: "mira_pictures", version: "1", title: "Pictures", body: "Read pictures" },
    ]);
    vi.spyOn(jobsApi, "listJobs").mockResolvedValue([]);
    const createJobSpy = vi.spyOn(jobsApi, "createJob").mockResolvedValue({
      id: "j-pdf",
      kind: "statement",
      status: "ready",
      title: "PDF",
      person: null,
      steps: [],
      fields: [],
      papers: [],
      blocks: [],
      needs: null,
      toast: null,
      can_undo: false,
    });

    function DropTrigger() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira()}>open</button>;
    }

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <DropTrigger />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByText("open"));
    const fileInput = await screen.findByLabelText(MIRA_COPY.en.addPicture);
    const pic = new File(["img"], "photo.png", { type: "image/png" });
    const pdf = new File(["pdf"], "cas.pdf", { type: "application/pdf" });
    fireEvent.change(fileInput, { target: { files: [pic, pdf] } });

    const notNow = await screen.findByRole("button", { name: MIRA_COPY.en.consentNotNow });
    fireEvent.click(notNow);

    await waitFor(() => expect(createJobSpy).toHaveBeenCalledWith({ files: [pdf] }));
  });

  it("9: switching language after a task card does not re-ask and duplicate the job", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_ON);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(jobsApi, "listJobs").mockResolvedValue([]);
    vi.spyOn(miraApi, "setPreferences").mockResolvedValue({ ...STATUS_ON, language: "hi" });
    const askSpy = vi.spyOn(miraApi, "askMira").mockResolvedValue({
      id: "t-job",
      thread_id: "th-1",
      language: "en",
      question: "I bought gold",
      route: "pattern",
      chips: [],
      blocks: [
        {
          type: "action",
          plain: "Gold job",
          job: {
            id: "j-gold",
            kind: "gold",
            status: "done",
            title: "Gold",
            person: null,
            steps: [],
            fields: [],
            papers: [],
            blocks: [],
            needs: null,
            toast: null,
            can_undo: true,
          },
        },
      ],
      highlight: null,
      test_version: false,
    });

    function LangHarness() {
      const { openMira, setLanguage } = useMira();
      return (
        <>
          <button type="button" onClick={() => openMira({ ask: "I bought gold" })}>ask</button>
          <button type="button" onClick={() => void setLanguage?.("hi")}>hi</button>
        </>
      );
    }

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <LangHarness />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByText("ask"));
    await waitFor(() => expect(askSpy).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByText("hi"));
    await waitFor(() => expect(miraApi.setPreferences).toHaveBeenCalledWith({ language: "hi" }));
    expect(askSpy).toHaveBeenCalledTimes(1);
  });

  it("10a: single picture routes to POST /mira/order-check and shows OrderCheck sheet", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_ON);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(jobsApi, "listJobs").mockResolvedValue([]);
    vi.spyOn(readWorker, "readPictureOnDevice").mockResolvedValue([{ text: "Redeem Alpha Fund" }]);
    const orderSpy = vi.spyOn(miraApi, "orderCheck").mockResolvedValue({
      sheet: "order",
      id: "ord-1",
      title: "Order check",
      subtitle: "Preview",
      left: [],
      right: [{ type: "figure", value: "₹10,000", tone: "plain", caption: "You will get", plain: "10000" }],
      fields: [],
    });

    function OpenBtn() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira()}>open</button>;
    }
    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <OpenBtn />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByText("open"));
    const fileInput = await screen.findByLabelText(MIRA_COPY.en.addPicture);
    const pic = new File(["img"], "order.png", { type: "image/png" });
    fireEvent.change(fileInput, { target: { files: [pic] } });

    await waitFor(() => expect(orderSpy).toHaveBeenCalledWith({ lines: ["Redeem Alpha Fund"] }));
    expect(await screen.findByText("You will get")).toBeInTheDocument();
  });

  it("10b: OrderCheck renders x/ask marks, live caption, choice buttons, and accessible empty unsure field", () => {
    const sheet: WideSheet = {
      sheet: "order",
      id: "ord-2",
      title: "Order check",
      subtitle: "Live",
      left: [],
      right: [
        { type: "figure", value: "₹5,000", tone: "plain", caption: "Net amount", plain: "5000" },
        {
          type: "rows",
          style: "checks",
          plain: "Checks",
          rows: [
            { label: "Not your folio", mark: "x" },
            { label: "Unclear units", mark: "ask" },
          ],
        },
      ],
      fields: [
        {
          key: "fund",
          label: "Fund",
          value: "f1",
          kind: "choice",
          options: [{ key: "f1", label: "Alpha" }, { key: "f2", label: "Beta" }],
          unsure: false,
        },
        { key: "units", label: "Units", value: null, kind: "text", unsure: true },
      ],
    };

    render(<OrderCheck sheet={sheet} liveVariant onClose={vi.fn()} />);
    expect(screen.getByText("Net amount")).toBeInTheDocument();
    expect(screen.getByText("✕")).toBeInTheDocument();
    expect(screen.getByText("?")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Units" })).toHaveTextContent("—");

    fireEvent.click(screen.getByRole("button", { name: "Fund: Alpha" }));
    expect(screen.getByRole("button", { name: "Alpha" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Beta" })).toBeInTheDocument();
  });

  it("11: LivesView does not save duplicate goal when re-read list already has it", async () => {
    vi.spyOn(livesApi, "getLivesSetup").mockResolvedValue({
      goals: [],
      all: null,
      examples: ["Home in 2030"],
      missing: null,
    });
    vi.spyOn(livesApi, "readGoal").mockResolvedValue({
      kind: "home",
      name: "Home",
      amount_today: "5000000",
      target_date: "2030-01-01",
      rows: [],
      ask: null,
    });
    vi.spyOn(livesApi, "getGoals").mockResolvedValue([
      { id: "g-1", kind: "home", name: "Home", amount_today: "5000000", target_date: "2030-01-01", movable: true, on: true },
    ]);
    const saveSpy = vi.spyOn(livesApi, "saveGoals").mockResolvedValue([]);

    render(<LivesView memberName="Asha" memberId={null} onClose={vi.fn()} />);
    const input = await screen.findByPlaceholderText(MIRA_COPY.en.livesInputPlaceholder);
    fireEvent.change(input, { target: { value: "Home 50L 2030" } });
    fireEvent.submit(input.closest("form")!);

    const yesBtn = await screen.findByRole("button", { name: MIRA_COPY.en.livesYesShowMe });
    fireEvent.click(yesBtn);
    await waitFor(() => expect(livesApi.getGoals).toHaveBeenCalled());
    expect(saveSpy).not.toHaveBeenCalled();
  });

  it("12: CheckTable does not mark cell confirmed when server rejects it", async () => {
    const onConfirm = vi.fn().mockResolvedValue(false);
    render(
      <CheckTable
        rows={[{ label: "Alpha", cells: ["100"], warn: true, open_cells: [{ cell: 0, field: "row_0_value" }] }]}
        onConfirmCell={onConfirm}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "100" }));
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "999" } });
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.confirmCell }));
    });
    expect(onConfirm).toHaveBeenCalledWith(0, 0, "999");
    expect(screen.getByRole("textbox")).toHaveValue("999");
  });

  it("15: VoiceChat hides empty question bubble, forwards onAgain, renders draft, and shows pendingPictureAsk", () => {
    const onAgain = vi.fn();
    const onConfirmPic = vi.fn();
    const turn: Turn = {
      id: "t-v",
      thread_id: "th-1",
      language: "en",
      question: "",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "chart",
          chart: "line",
          plain: "Chart",
          points: [{ x: "A", y: "1" }, { x: "B", y: "2" }],
          tabs: [{ key: "m1", label: "Asha", on: true }, { key: "m2", label: "Vikram", on: false }],
        },
        {
          type: "next",
          style: "pills",
          plain: "Draft",
          items: [{ label: "Draft msg", do: { kind: "draft", title: "My Draft", text: "Hello insurer" } }],
        },
      ],
    };

    const { container } = render(
      <VoiceChat
        turns={[turn]}
        pendingPictureAsk={{ count: 1, busy: false }}
        onConfirmSendPictures={onConfirmPic}
        onCancelSendPictures={vi.fn()}
        onAgain={onAgain}
        onEnd={vi.fn()}
      />,
    );

    expect(container.querySelector(".mira-qq")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Vikram" }));
    expect(onAgain).toHaveBeenCalledWith(turn, expect.objectContaining({ memberKey: "m2" }));

    fireEvent.click(screen.getByRole("button", { name: "Draft msg" }));
    expect(screen.getByText("Hello insurer")).toBeInTheDocument();

    expect(screen.getByText(MIRA_COPY.en.cannotReadOnDevice)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: MIRA_COPY.en.sendPictureToServer }));
    expect(onConfirmPic).toHaveBeenCalled();
  });

  it("16: BriefingCard masks rupee amounts when hidden is true", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(STATUS_ON);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue({
      id: "b-1",
      since: "Since yesterday",
      sentence: "Your portfolio gained ₹12,500.",
      rows: [{ label: "Alpha", value: "₹12,500" }],
      items: [],
      footer: "Total ₹5,00,000",
    });

    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <BriefingCard hidden />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    expect(await screen.findByTestId("mira-briefing-card")).toBeInTheDocument();
    expect(screen.queryByText(/12,500|5,00,000/)).toBeNull();
    expect(screen.getAllByText(/••••/).length).toBeGreaterThanOrEqual(2);
  });

  it("15c: does not fetch sheet (403) while consent is still needed", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({
      ...STATUS_ON,
      consent: { ...STATUS_ON.consent, mira: null },
    });
    vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue([
      { key: "mira", version: "1", title: "Mira", body: "Consent body" },
    ]);
    const sheetSpy = vi.spyOn(miraApi, "getSheet").mockResolvedValue({
      sheet: "pitch",
      id: "p1",
      title: "Pitch",
      subtitle: "",
      left: [],
      right: [],
    });

    function PasteBtn() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira({ sheet: "pitch" })}>paste</button>;
    }
    render(
      <MemoryRouter>
        <ScopeContext.Provider value={SCOPE}>
          <MiraProvider>
            <PasteBtn />
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByText("paste"));
    expect(await screen.findByRole("button", { name: MIRA_COPY.en.consentAgree })).toBeInTheDocument();
    expect(sheetSpy).not.toHaveBeenCalled();
  });
});
