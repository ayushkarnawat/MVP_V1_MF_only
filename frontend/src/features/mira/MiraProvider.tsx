import {
  createContext,
  lazy,
  Suspense,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";
import { useLocation, useNavigate } from "react-router";
import { ApiError } from "../../lib/apiClient";
import { useScope } from "../../shell/scope/ScopeContext";
import { useOptionalAuth } from "../auth/AuthContext";
import { BriefingPopup } from "./BriefingPopup";
import { pickBiggestMove } from "./circle/pick";
import { MIRA_COPY } from "./copy";
import type { SendReact } from "./KnowsAboutYou";
import { askMira, getBriefing, getMiraStatus, orderCheck, postPoints, sendReaction, changeMemory, setPreferences, type PointsIn } from "./miraApi";
import { cancelJob, confirmJob, createJob, getJob, listJobs, undoJob } from "./jobsApi";
import { MiraErrorBoundary } from "./MiraErrorBoundary";
import { PanelHeader } from "./PanelHeader";
import type { OcrLine } from "./pictures/readWorker";
import { DropAnywhere, MAX_MIRA_FILE_BYTES, MAX_MIRA_FILES } from "./jobs/DropAnywhere";
import { Toast } from "./Toast";
import type { AskAgain } from "./MiraPanel";
import type { Briefing, Chip, ConsentKey, Do, Job, Lang, MiraStatus, PageContext, Sheet, Turn, WideSheet } from "./types";
import type { CircleChartRegistration, ToastItem, UseMiraValue } from "./uiTypes";

const LazyMiraPanel = lazy(() =>
  import("./MiraPanel").then(m => ({ default: m.MiraPanel })),
);
const LazySheetHost = lazy(() => import("./SheetHost").then(m => ({ default: m.SheetHost })));

const DEFAULT_MIRA: UseMiraValue = {
  status: null,
  briefing: null,
  openMira: () => {},
  close: () => {},
  isOpen: false,
  activeSheet: null,
  closeSheet: () => {},
  off: true,
};

const BRIEFING_SEEN_KEY = "mira:briefing:shown";

function isHomePath(pathname: string): boolean {
  return pathname === "/" || pathname === "/home";
}

function briefingToTurn(briefing: Briefing, language: Lang, title: string): Turn {
  return {
    id: "briefing",
    thread_id: "briefing",
    language,
    question: title,
    route: "button",
    chips: [],
    highlight: null,
    test_version: false,
    blocks: [
      { type: "sentence", text: briefing.sentence, plain: briefing.sentence },
      ...(briefing.rows.length > 0
        ? [{ type: "rows" as const, style: "lines" as const, rows: briefing.rows, plain: briefing.rows.map(r => `${r.label} ${r.value ?? ""}`).join(" ") }]
        : []),
    ],
  };
}

const MiraContext = createContext<UseMiraValue>(DEFAULT_MIRA);

// oxlint-disable-next-line react/only-export-components -- hook exported alongside provider
export function useMira(): UseMiraValue {
  return useContext(MiraContext);
}

function pageLabelFromRoute(route: string, copy: (typeof MIRA_COPY)["en"]): string {
  if (route.includes("tax-and-gains")) return copy.pageTax;
  if (route.includes("what-if")) return copy.pageWhatIf;
  if (route.includes("overlap")) return copy.pageOverlap;
  if (route.includes("vault")) return copy.pageVault;
  if (route.includes("planning")) return copy.pagePlanning;
  if (route.includes("mutual-funds")) return copy.pageOverview;
  return copy.pageHome;
}

function suggestionsFor(route: string, copy: (typeof MIRA_COPY)["en"]): readonly string[] {
  const page = (["tax", "overlap", "vault", "planning", "mutual-funds"] as const).find(key => route.includes(key));
  return page ? copy.pageSuggestions[page] : copy.defaultSuggestions;
}

/** `phone`: the phone app has no addresses. It says itself, with `showHome`, when its first page is on screen. */
export function MiraProvider({ children, phone = false }: { children: ReactNode; phone?: boolean }) {
  const { viewMode, memberId, scopeKey, selectedMember } = useScope();
  const auth = useOptionalAuth();
  const accountId = auth?.me?.user_id ?? null;
  const location = useLocation();
  const navigate = useNavigate();

  const [status, setStatus] = useState<UseMiraValue["status"]>(null);
  const copy = MIRA_COPY[status?.language ?? "en"];
  const [notEnabled, setNotEnabled] = useState(false);
  const [consentNeeded, setConsentNeeded] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [popupOpen, setPopupOpen] = useState(false);
  const [toast, setToast] = useState<ToastItem | null>(null);
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [threadId, setThreadId] = useState<string | undefined>(undefined);
  const [streaming, setStreaming] = useState(false);
  const [steps, setSteps] = useState<string[]>([]);
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null);
  const [streamError, setStreamError] = useState<{ text: string; retry: boolean } | null>(null);
  const [scopeNotice, setScopeNotice] = useState<string | null>(null);
  const [overridePage, setOverridePage] = useState<Partial<PageContext> | null>(null);
  const [activeHighlight, setActiveHighlight] = useState<string | null>(null);
  const [activeSheet, setActiveSheet] = useState<Sheet | null>(null);
  const [sheetId, setSheetId] = useState<string | undefined>(undefined);
  const [orderSheet, setOrderSheet] = useState<WideSheet | null>(null);
  const [lastCircle, setLastCircle] = useState<{ body: PointsIn; dates: string[]; turnId: string } | null>(null);
  const [circleRange, setCircleRange] = useState<{ chart: string; series: string; fromIndex: number; toIndex: number } | null>(null);
  const [jobs, setJobs] = useState<Record<string, Job>>({});
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [readOnDeviceJobs, setReadOnDeviceJobs] = useState<Record<string, boolean>>({});
  const [pendingPictureAsk, setPendingPictureAsk] = useState<{ files: File[]; busy: boolean; onSuccess?: () => void } | null>(null);
  const [focusSignal, setFocusSignal] = useState(0);
  const [languageBusy, setLanguageBusy] = useState(false);
  const [promisesVersion, setPromisesVersion] = useState(0);
  const [statusFailed, setStatusFailed] = useState(false);
  const [takingFiles, setTakingFiles] = useState(false);
  const takingRef = useRef(false);
  /** A permission asked for at its first use. `then` goes on with what the person was doing. */
  const [consentAsk, setConsentAsk] = useState<{ key: ConsentKey; then?: () => void; dropped?: () => void } | null>(null);

  const activeJob = activeJobId ? (jobs[activeJobId] ?? null) : null;
  const updateJob = useCallback((job: Job) => {
    setJobs(prev => ({ ...prev, [job.id]: job }));
  }, []);

  const abortRef = useRef<AbortController | null>(null);
  const streamingRef = useRef(streaming);
  streamingRef.current = streaming;
  const pendingLanguageRef = useRef<Lang | null>(null);
  const lastAskRef = useRef<
    | { kind: "ask"; args: [string, Partial<PageContext>?, AskAgain?] }
    | { kind: "points"; body: PointsIn; dates?: string[]; replaceTurnId?: string }
    | null
  >(null);
  // The last question that got an answer, with the page and person it was asked for. A new language asks it again.
  const lastDoneRef = useRef<
    | { kind: "ask"; text: string; page: PageContext; again: AskAgain; turnId: string }
    | { kind: "points"; body: PointsIn; dates?: string[]; turnId: string }
    | null
  >(null);
  const busyJobsRef = useRef(new Set<string>());
  const turnsRef = useRef(turns);
  turnsRef.current = turns;
  const lastCircleRef = useRef(lastCircle);
  lastCircleRef.current = lastCircle;
  const circleRegRef = useRef<CircleChartRegistration | null>(null);
  const pendingNavCardRef = useRef<{ href: string; card: string } | null>(null);
  const triggerRef = useRef<HTMLElement | null>(null);
  const prevScopeRef = useRef<string>(scopeKey);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadStatus = useCallback(async (signal?: AbortSignal): Promise<MiraStatus | "off" | null> => {
    try {
      const found = await getMiraStatus(signal);
      if (signal?.aborted) return null;
      setStatus(found);
      setNotEnabled(!found.enabled);
      setStatusFailed(false);
      setConsentNeeded(!found.consent?.mira);
      return found.enabled ? found : "off";
    } catch (err) {
      if (signal?.aborted) return null;
      if (!(err instanceof ApiError && err.status === 404)) { setStatusFailed(true); return null; }
      setNotEnabled(true);
      return "off";
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadStatus(controller.signal);
    return () => controller.abort();
  }, [loadStatus]);

  // Another page: the page Mira was opened with no longer counts, and any card highlight is cleared unless just navigated to it.
  useEffect(() => {
    setOverridePage(null);
    const pending = pendingNavCardRef.current;
    if (pending && location.pathname === pending.href) {
      pendingNavCardRef.current = null;
    } else {
      pendingNavCardRef.current = null;
      setActiveHighlight(null);
    }
  }, [location.pathname]);

  const [phoneHome, setPhoneHome] = useState(false);
  const phoneOpenRef = useRef<((href: string) => boolean) | null>(null);
  const onPhoneOpen = useCallback((open: ((href: string) => boolean) | null) => { phoneOpenRef.current = open; }, []);
  const onHome = phone ? phoneHome : isHomePath(location.pathname);

  // The pop-up belongs to Home, and opening Mira answers it.
  useEffect(() => { if (!onHome || isOpen) setPopupOpen(false); }, [onHome, isOpen]);
  // The 1,000 lives lie on Home. Leaving Home closes them, or Mira would stay open with nothing to see.
  const wasOnHome = useRef(onHome);
  useEffect(() => {
    if (wasOnHome.current && !onHome && activeSheet === "lives") { setActiveSheet(null); setIsOpen(false); }
    wasOnHome.current = onHome;
  }, [onHome, activeSheet]);

  useEffect(() => {
    if ((!isOpen && !onHome) || !status?.enabled || consentNeeded) return;
    const controller = new AbortController();
    getBriefing(controller.signal)
      .then(b => setBriefing(old => b ?? old))
      .catch(() => {});
    return () => controller.abort();
  }, [isOpen, onHome, status?.enabled, consentNeeded]);

  useEffect(() => {
    if (!onHome || !status?.enabled || consentNeeded || !status.popup || !briefing || isOpen) return;
    try {
      if (sessionStorage.getItem(BRIEFING_SEEN_KEY)) return;
    } catch {
      // sessionStorage unavailable
    }
    const timer = setTimeout(() => {
      if (document.querySelector('[role="dialog"]')) return;
      try {
        sessionStorage.setItem(BRIEFING_SEEN_KEY, briefing.id);
      } catch {
        // ignore
      }
      setPopupOpen(true);
    }, 600);
    return () => clearTimeout(timer);
  }, [onHome, status?.enabled, status?.popup, consentNeeded, briefing, isOpen]);

  useEffect(() => {
    if (typeof document === "undefined") return;
    if (isOpen) {
      document.documentElement.classList.add("mira-open");
    } else {
      document.documentElement.classList.remove("mira-open");
    }
    return () => {
      document.documentElement.classList.remove("mira-open");
    };
  }, [isOpen]);

  const whoLabel = viewMode === "member" && selectedMember ? selectedMember.name : copy.wholeFamily;

  useEffect(() => {
    if (prevScopeRef.current === scopeKey) return;
    prevScopeRef.current = scopeKey;
    pendingLanguageRef.current = null;
    lastAskRef.current = null;
    lastDoneRef.current = null;
    abortRef.current?.abort();
    abortRef.current = null;
    const hadConversation = turns.length > 0 || streaming || pendingQuestion !== null;
    setTurns([]);
    setThreadId(undefined);
    setStreaming(false);
    setSteps([]);
    setPendingQuestion(null);
    setStreamError(null);
    setActiveHighlight(null);
    setLastCircle(null);
    setCircleRange(null);
    if (hadConversation) {
      setScopeNotice(copy.scopeResetNotice.replace("{who}", whoLabel));
    }
  }, [scopeKey, whoLabel, turns.length, streaming, pendingQuestion, copy]);

  useEffect(() => {
    if (typeof document === "undefined") return;
    if (!status?.enabled || consentNeeded) {
      document.head.querySelector('link[rel="manifest"][data-mira-manifest]')?.remove();
      return;
    }
    let link = document.head.querySelector<HTMLLinkElement>('link[rel="manifest"][href="/manifest.webmanifest"]');
    let created = false;
    if (!link) {
      link = document.createElement("link");
      link.rel = "manifest";
      link.href = "/manifest.webmanifest";
      link.dataset.miraManifest = "1";
      document.head.appendChild(link);
      created = true;
    }
    return () => {
      if (created) link?.remove();
    };
  }, [status?.enabled, consentNeeded]);

  useEffect(() => {
    if (!status?.enabled || consentNeeded) return;
    if (typeof navigator !== "undefined" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/mira-share-sw.js").catch(() => {});
    }
    if (accountId && typeof window !== "undefined" && "caches" in window) {
      void window.caches
        .open("mira-share-meta")
        .then(cache => cache.put("/__mira-account", new Response(accountId)))
        .catch(() => {});
    }
  }, [status?.enabled, consentNeeded, accountId]);

  useEffect(() => {
    if (!isOpen || !status?.enabled || consentNeeded) return;
    const controller = new AbortController();
    listJobs(controller.signal)
      .then(list => {
        setJobs(prev => {
          const next = { ...prev };
          for (const j of list) next[j.id] = j;
          return next;
        });
        const openJob = list.find(j => j.status === "reading" || j.status === "needs" || j.status === "ready");
        if (openJob) setActiveJobId(prev => prev ?? openJob.id);
      })
      .catch(() => {});
    return () => controller.abort();
  }, [isOpen, status?.enabled, consentNeeded]);

  const showToast = useCallback((text: string, onUndo?: () => void, durationMs = 5000) => {
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    setToast({ text, onUndo });
    toastTimerRef.current = setTimeout(() => setToast(null), durationMs);
  }, []);

  const failedWords = useCallback((err: unknown) =>
    (err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined) ?? copy.streamFailedText, [copy]);

  const handleJobDone = useCallback((doneJob: Job) => {
    updateJob(doneJob);
    if (doneJob.toast) {
      showToast(
        doneJob.toast,
        doneJob.can_undo
          ? () => {
              if (busyJobsRef.current.has(doneJob.id)) return;
              busyJobsRef.current.add(doneJob.id);
              void undoJob(doneJob.id)
                .then(undone => {
                  updateJob(undone);
                  showToast(undone.toast ?? copy.undone);
                })
                .catch(err => showToast(failedWords(err)))
                .finally(() => busyJobsRef.current.delete(doneJob.id));
            }
          : undefined,
        10_000,
      );
    }
  }, [updateJob, showToast, copy.undone, failedWords]);

  const handleJobUndone = useCallback((undoneJob: Job) => {
    updateJob(undoneJob);
    showToast(undoneJob.toast ?? copy.undone);
  }, [updateJob, showToast, copy.undone]);

  const handleJobAction = useCallback((id: string, act: "confirm" | "undo" | "cancel") => {
    if (busyJobsRef.current.has(id)) return;   // a second tap while the first is on its way
    busyJobsRef.current.add(id);
    const req = act === "confirm" ? confirmJob(id) : act === "undo" ? undoJob(id) : cancelJob(id);
    void req
      .then(updated => {
        updateJob(updated);
        if (act === "confirm" && updated.status === "done") handleJobDone(updated);
        else if (act === "undo") handleJobUndone(updated);
      })
      .catch(err => showToast(failedWords(err)))
      .finally(() => busyJobsRef.current.delete(id));
  }, [updateJob, handleJobDone, handleJobUndone, showToast, failedWords]);

  const isPictureFile = (file: File) =>
    file.type.startsWith("image/") || /\.(png|jpe?g|webp|gif|bmp|heic|heif)$/i.test(file.name);

  const finishJobCreated = useCallback((job: Job, fileCount: number, onDevice: boolean, onSuccess?: () => void) => {
    updateJob(job);
    if (onDevice) setReadOnDeviceJobs(prev => ({ ...prev, [job.id]: true }));
    setActiveJobId(job.id);
    setIsOpen(true);
    if (fileCount >= 2) {
      setActiveSheet("drawer");
      setSheetId(job.id);
    }
    onSuccess?.();
  }, [updateJob]);

  /** `finished` is called when the files are with the server or the person said no: a shared file is then forgotten. */
  const takeFiles = useCallback(async (files: File[], finished?: () => void, picturesOn = Boolean(status?.pictures)) => {
    if (files.length === 0 || takingRef.current) return;
    if (files.length > MAX_MIRA_FILES) {
      finished?.();
      showToast(copy.maxFilesError);
      return;
    }
    if (files.some(f => f.size > MAX_MIRA_FILE_BYTES)) {
      finished?.();
      showToast(copy.maxFileSizeError);
      return;
    }
    const pictures = files.filter(isPictureFile);
    const others = files.filter(f => !isPictureFile(f));
    if (pictures.length > 0 && !picturesOn) {
      setIsOpen(true);
      if (status?.offer?.includes("mira_pictures")) {
        setConsentAsk({
          key: "mira_pictures",
          then: () => void takeFilesRef.current(files, finished, true),
          dropped: () => {
            if (others.length > 0) void takeFilesRef.current(others, finished);
            else finished?.();
          },
        });
      } else {
        setPendingPictureAsk({ files, busy: false, onSuccess: finished });
      }
      return;
    }
    takingRef.current = true;
    setTakingFiles(true);
    try {
      let rows: (OcrLine & { picture: number })[] | undefined;
      if (pictures.length > 0) {
        try {
          const { readPictureOnDevice } = await import("./pictures/readWorker");
          rows = [];
          for (const [picture, file] of pictures.entries()) {
            for (const line of await readPictureOnDevice(file)) rows.push({ ...line, picture });
          }
        } catch {
          // Only the reading failed. The picture itself goes to the server only after a yes.
          setPendingPictureAsk({ files, busy: false, onSuccess: finished });
          setIsOpen(true);
          return;
        }
      }
      if (pictures.length === 1 && others.length === 0 && rows !== undefined) {
        try {
          const sheet = await orderCheck({ lines: rows.map(r => r.text) });
          setOrderSheet(sheet);
          setActiveSheet("order");
          setSheetId(sheet.id);
          setIsOpen(true);
          finished?.();
          return;
        } catch (err) {
          const code = err instanceof ApiError ? (err.payload as { code?: string } | null)?.code : undefined;
          if (code !== "not_found") throw err;
        }
      }
      const job = await createJob({ ...(others.length > 0 ? { files: others } : {}), ...(rows ? { rows } : {}) });
      finishJobCreated(job, files.length, rows !== undefined && others.length === 0, finished);
    } catch (err) {
      showToast(failedWords(err));
    } finally {
      takingRef.current = false;
      setTakingFiles(false);
    }
  }, [copy.maxFilesError, copy.maxFileSizeError, failedWords, finishJobCreated, showToast, status?.pictures, status?.offer]);
  const takeFilesRef = useRef(takeFiles);
  takeFilesRef.current = takeFiles;

  const handleConfirmSendPictures = useCallback(async () => {
    if (!pendingPictureAsk || pendingPictureAsk.busy) return;
    const { files, onSuccess } = pendingPictureAsk;
    setPendingPictureAsk(prev => (prev ? { ...prev, busy: true } : null));
    try {
      const job = await createJob({ files });
      setPendingPictureAsk(null);
      finishJobCreated(job, files.length, false, onSuccess);
    } catch (err) {
      setPendingPictureAsk(prev => (prev ? { ...prev, busy: false } : null));
      showToast(failedWords(err));
    }
  }, [pendingPictureAsk, finishJobCreated, showToast, failedWords]);

  // No to the picture is not a no to the PDF beside it.
  const handleCancelSendPictures = useCallback(() => {
    if (!pendingPictureAsk) return;
    const { files, onSuccess } = pendingPictureAsk;
    setPendingPictureAsk(null);
    const others = files.filter(f => !isPictureFile(f));
    if (others.length > 0) void takeFiles(others, onSuccess);
    else onSuccess?.();
  }, [pendingPictureAsk, takeFiles]);

  useEffect(() => {
    if (!accountId || !status?.enabled || consentNeeded || typeof window === "undefined" || !("caches" in window)) return;
    const params = new URLSearchParams(window.location.search);
    const hasShareParam = params.get("mira-share") === "1";
    if (!hasShareParam && !isOpen) return;
    if (hasShareParam) {
      params.delete("mira-share");
      const nextSearch = params.toString();
      window.history.replaceState(null, "", `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ""}${window.location.hash}`);
    }

    let cancelled = false;
    const take = async () => {
      const cache = await window.caches.open("mira-share");
      const keys = await cache.keys();
      if (cancelled || keys.length === 0) return;
      const files: File[] = [];
      let accountMismatch = false;
      for (const req of keys) {
        const res = await cache.match(req);
        if (res) {
          const fileAccount = res.headers.get("X-Mira-Account");
          // No mark: it was shared while nobody was signed in, so nobody knows whose it is.
          if (fileAccount !== accountId) {
            accountMismatch = true;
            break;
          }
          const blob = await res.blob();
          const rawName = res.headers.get("X-Mira-Filename") ?? `shared-${files.length}`;
          files.push(new File([blob], decodeURIComponent(rawName), { type: blob.type }));
        }
      }
      if (accountMismatch) {
        await window.caches.delete("mira-share");
        return;
      }
      if (cancelled || files.length === 0) return;
      await takeFilesRef.current(files, () => {
        void window.caches.open("mira-share").then(c => Promise.all(keys.map(req => c.delete(req))));
      });
    };
    // With two tabs open only one of them takes the shared files.
    const locks = navigator.locks as LockManager | undefined;
    void (locks ? locks.request("mira-share", { ifAvailable: true }, lock => (lock ? take() : undefined)) : take()).catch(() => {});
    return () => { cancelled = true; };
  }, [status?.enabled, consentNeeded, isOpen, accountId]);

  // Poll reading jobs every 2s while shown, Mira is open, page is visible, and < 5 minutes elapsed.
  const [pageHidden, setPageHidden] = useState(
    typeof document !== "undefined" ? document.visibilityState === "hidden" : false,
  );
  useEffect(() => {
    if (typeof document === "undefined") return;
    const onVis = () => setPageHidden(document.visibilityState === "hidden");
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  const pollStartRef = useRef<Record<string, number>>({});
  // A text, so that the timers start again only when the set of jobs changes, not with every reply.
  const shownReadingIds = useMemo(() => {
    if (!isOpen || pageHidden) return "";
    const ids = new Set<string>();
    if (activeJob && activeJob.status === "reading") ids.add(activeJob.id);
    for (const t of turns) {
      for (const b of t.blocks) {
        if (b.type === "action") {
          const j = jobs[b.job.id] ?? b.job;
          if (j.status === "reading") ids.add(j.id);
        }
      }
    }
    return Array.from(ids).sort().join(",");
  }, [isOpen, pageHidden, activeJob, turns, jobs]);

  useEffect(() => {
    const readingIds = shownReadingIds ? shownReadingIds.split(",") : [];
    // Out of "reading" (a password question, say) and back again: five new minutes.
    for (const id of Object.keys(pollStartRef.current)) if (!readingIds.includes(id)) delete pollStartRef.current[id];
    if (readingIds.length === 0) return;
    let cancelled = false;
    const controllers: AbortController[] = [];
    const timers: ReturnType<typeof setTimeout>[] = [];

    for (const id of readingIds) {
      pollStartRef.current[id] ??= Date.now();
      const pollOnce = () => {
        if (cancelled) return;
        if (Date.now() - pollStartRef.current[id] >= 300_000) return;
        const timer = setTimeout(() => {
          if (cancelled) return;
          if (Date.now() - pollStartRef.current[id] >= 300_000) return;
          const controller = new AbortController();
          controllers.push(controller);
          getJob(id, controller.signal)
            .then(fresh => {
              if (cancelled || controller.signal.aborted) return;
              updateJob(fresh);
              if (fresh.status === "reading") pollOnce();
            })
            .catch(() => {
              if (!cancelled && !controller.signal.aborted) pollOnce();
            });
        }, 2000);
        timers.push(timer);
      };
      pollOnce();
    }

    return () => {
      cancelled = true;
      timers.forEach(clearTimeout);
      controllers.forEach(c => c.abort());
    };
  }, [shownReadingIds, updateJob]);

  const currentChips = useMemo<Chip[]>(() => {
    const route = overridePage?.route ?? location.pathname;
    return [
      { kind: "page", key: route, label: pageLabelFromRoute(route, copy) },
      {
        kind: "person",
        key: viewMode === "member" && memberId ? memberId : "family",
        label: whoLabel,
      },
      ...(overridePage?.period ? [{ kind: "period" as const, key: overridePage.period, label: overridePage.period }] : []),
    ];
  }, [overridePage, location.pathname, viewMode, memberId, whoLabel, copy]);

  const runAsk = useCallback(
    (text: string, pagePatch?: Partial<PageContext>, again?: AskAgain, retryWithoutThread = false) => {
      const isReplace = Boolean(again?.replace);
      const sentThreadId = retryWithoutThread ? undefined : threadId;
      lastAskRef.current = { kind: "ask", args: [text, pagePatch, again] };
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStreaming(true);
      setSteps([]);
      // With a replacement the old figures stay until the new ones come.
      setPendingQuestion(isReplace ? null : text);
      setStreamError(null);
      setScopeNotice(null);
      setActiveHighlight(null);

      const page: PageContext = {
        route: pagePatch?.route ?? overridePage?.route ?? location.pathname,
        member_id: again?.memberKey ? (again.memberKey === "family" ? null : again.memberKey)
          : (pagePatch?.member_id ?? (viewMode === "member" ? memberId : null)),
        scheme_id: pagePatch?.scheme_id ?? overridePage?.scheme_id,
        card: pagePatch?.card ?? overridePage?.card,
        period: pagePatch?.period ?? overridePage?.period,
      };

      askMira(
        {
          text,
          thread_id: sentThreadId,
          chips: again?.chips ?? currentChips,
          page,
          language: again?.language ?? status?.language ?? "en",
          source: again?.source ?? (isReplace ? "button" : "typed"),
          ...(again?.sliders ? { sliders: again.sliders } : {}),
        },
        {
          signal: controller.signal,
          onStep: stepText => {
            setSteps(prev => [...prev, stepText]);
          },
        },
      )
        .then(turn => {
          if (controller.signal.aborted) return;
          setTurns(prev => (again?.replace ? prev.map(old => (old.id === again.replace ? turn : old)) : [...prev, turn]));
          lastDoneRef.current = { kind: "ask", text, page, again: { ...again, chips: again?.chips ?? currentChips }, turnId: turn.id };
          setThreadId(turn.thread_id);
          setStreaming(false);
          setPendingQuestion(null);
          setSteps([]);
          setActiveHighlight(turn.highlight);
        })
        .catch(err => {
          if (controller.signal.aborted) return;
          const said = err instanceof ApiError ? (err.payload as { code?: string; message?: string } | null) : null;
          if (said?.code === "not_found" && sentThreadId && !retryWithoutThread) {
            setThreadId(undefined);
            runAsk(text, pagePatch, again, true);
            return;
          }
          setStreaming(false);
          if (err instanceof ApiError && err.status === 403) {
            setConsentNeeded(true);
            setPendingQuestion(null);
            return;
          }
          setPendingQuestion(text);
          // The server's own sentence is ready to show. Asking again cannot help with a daily limit or a long question.
          setStreamError(said?.code && said.message
            ? { text: said.message, retry: said.code !== "limit_reached" && said.code !== "too_long" }
            : { text: copy.streamFailedText, retry: true });
        });
    },
    [overridePage, location.pathname, viewMode, memberId, threadId, currentChips, status?.language, copy],
  );

  const runPoints = useCallback(
    (body: PointsIn, dates?: string[], replaceTurnId?: string, retryWithoutThread = false) => {
      const sentThreadId = retryWithoutThread ? undefined : threadId;
      const resolvedBody: PointsIn = {
        ...body,
        member_id: body.member_id ?? (viewMode === "member" ? memberId : null),
        ...(sentThreadId ? { thread_id: sentThreadId } : {}),
      };
      lastAskRef.current = { kind: "points", body: resolvedBody, dates, replaceTurnId };
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStreaming(true);
      setSteps([]);
      setPendingQuestion(replaceTurnId ? null : copy.circleAsked);
      setStreamError(null);
      setScopeNotice(null);
      setActiveHighlight(null);

      postPoints(resolvedBody, controller.signal)
        .then(turn => {
          if (controller.signal.aborted) return;
          setTurns(prev => (replaceTurnId ? prev.map(old => (old.id === replaceTurnId ? turn : old)) : [...prev, turn]));
          lastDoneRef.current = { kind: "points", body: resolvedBody, dates, turnId: turn.id };
          setThreadId(turn.thread_id);
          setStreaming(false);
          setPendingQuestion(null);
          setSteps([]);
          setActiveHighlight(turn.highlight);
          const resolvedDates = dates ?? circleRegRef.current?.dates ?? lastCircleRef.current?.dates ?? [];
          setLastCircle({ body: resolvedBody, dates: resolvedDates, turnId: turn.id });
        })
        .catch(err => {
          if (controller.signal.aborted) return;
          const said = err instanceof ApiError ? (err.payload as { code?: string; message?: string } | null) : null;
          if (said?.code === "not_found" && sentThreadId && !retryWithoutThread) {
            setThreadId(undefined);
            runPoints(body, dates, replaceTurnId, true);
            return;
          }
          setStreaming(false);
          if (err instanceof ApiError && err.status === 403) {
            setConsentNeeded(true);
            setPendingQuestion(null);
            return;
          }
          setPendingQuestion(copy.circleAsked);
          setStreamError(said?.code && said.message
            ? { text: said.message, retry: said.code !== "limit_reached" && said.code !== "too_long" }
            : { text: copy.streamFailedText, retry: true });
        });
    },
    [viewMode, memberId, threadId, copy],
  );

  const openSheet = useCallback((sheet: Sheet | null, id?: string) => {
    setActiveSheet(sheet);
    setSheetId(id);
    if (sheet === "lives" && !phone && !isHomePath(location.pathname)) void navigate("/home");
  }, [phone, location.pathname, navigate]);

  const openMira = useCallback(
    (o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string; points?: PointsIn; dates?: string[]; replace?: boolean }) => {
      const open = () => {
        triggerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        setOverridePage(o?.page ?? null);
        openSheet(o?.sheet ?? null, o?.id);
        setIsOpen(true);
        if (o?.points) runPoints(o.points, o.dates, o.replace ? lastCircleRef.current?.turnId : undefined);
        else if (o?.ask) runAsk(o.ask, o.page);
      };
      if (notEnabled) showToast(copy.notEnabledToast);
      else if (status) {
        open();
        void loadStatus();   // permission, language and quick mode may have changed since
      }
      // Still loading, or the first try failed: ask once more before saying anything.
      else void loadStatus().then(found => {
        if (found === "off") showToast(copy.notEnabledToast);
        else if (found) open();
        else showToast(copy.streamFailedText);
      });
    },
    [notEnabled, status, showToast, runAsk, runPoints, loadStatus, openSheet, copy],
  );

  // The 1,000 lives take the panel's place, so Mira closes with them. Every other sheet lies over the panel.
  const closeSheet = useCallback(() => {
    if (activeSheet === "lives") setIsOpen(false);
    setActiveSheet(null);
    setOrderSheet(null);
  }, [activeSheet]);

  const close = useCallback(() => {
    pendingLanguageRef.current = null;
    abortRef.current?.abort();
    setIsOpen(false);
    setActiveSheet(null);
    setOrderSheet(null);
    setStreaming(false);
    setPendingQuestion(null);
    setActiveHighlight(null);
    setCircleRange(null);
  }, []);

  // Back to the button that opened Mira. The top bar's own button was away while Mira was open, so find the new one.
  const wasOpen = useRef(false);
  useEffect(() => {
    if (wasOpen.current && !isOpen) {
      const from = triggerRef.current;
      (from?.isConnected && from !== document.body ? from : document.querySelector<HTMLElement>("[data-mira-door]"))?.focus();
    }
    wasOpen.current = isOpen;
  }, [isOpen]);

  const handleNewChat = useCallback(() => {
    pendingLanguageRef.current = null;
    lastAskRef.current = null;
    lastDoneRef.current = null;
    abortRef.current?.abort();
    setTurns([]);
    setThreadId(undefined);
    setStreaming(false);
    setSteps([]);
    setPendingQuestion(null);
    setStreamError(null);
    setScopeNotice(null);
    setActiveHighlight(null);
    setLastCircle(null);
    setCircleRange(null);
    setActiveJobId(null);
  }, []);

  // "Noted" is said only once the server has it. Undo is a reaction too: "undo" takes the last one back.
  const handleReact = useCallback<SendReact>(async (d, onUndone) => {
    try {
      await sendReaction({ target: d.target, id: d.id, value: d.value });
    } catch (err) {
      showToast(failedWords(err));
      return false;
    }
    const undo = () => {
      sendReaction({ target: d.target, id: d.id, value: "undo" })
        .then(() => { onUndone?.(); showToast(copy.undone); })
        .catch(err => showToast(failedWords(err)));
    };
    // A forgotten memory is deleted for good on the server, so there is nothing to undo.
    if (d.target === "memory") {
      if (d.value === "forget" || d.value === "no") showToast(copy.memoryForgottenToast);
      else showToast(copy.memoryConfirmedToast, undo);
    }
    else if (d.target === "suggestion") showToast(copy.suggestionNotedToast);
    else if (d.value === "not_useful") showToast(copy.notUsefulToast);
    return true;
  }, [copy, failedWords, showToast]);

  const handleChangeMemory = useCallback(async (id: string, text: string) => {
    try {
      await changeMemory(id, text);
      showToast(copy.memoryUpdatedToast);
      return true;
    } catch (err) {
      showToast(failedWords(err));
      return false;
    }
  }, [copy, failedWords, showToast]);

  const goTo = useCallback((href: string, card?: string) => {
    if (phone) {
      // Mira covers the whole phone, so it makes way for the page.
      if (phoneOpenRef.current?.(href)) close();
      else showToast(copy.phoneOnlyWebsite);
      return;
    }
    if (card) {
      if (href !== location.pathname) {
        pendingNavCardRef.current = { href, card };
      }
      setActiveHighlight(card);
    }
    void navigate(href);
  }, [phone, close, showToast, copy, location.pathname, navigate]);

  /** A button on the pop-up or on the Home card. The panel opens with the briefing on top. */
  const fromBriefing = useCallback((d: Do) => {
    setPopupOpen(false);
    if (d.kind === "react") { void handleReact(d); return; }
    if (d.kind === "open") { goTo(d.href, d.card); return; }
    if (briefing) {
      const turn = briefingToTurn(briefing, status?.language ?? "en", copy.briefingTitle);
      setTurns(prev => (prev.some(t => t.id === "briefing") ? prev : [turn, ...prev]));
    }
    if (d.kind === "ask") openMira({ ask: d.text });
    else if (d.kind === "sheet") openMira({ sheet: d.sheet, id: d.id });
    else openMira();
  }, [briefing, copy.briefingTitle, goTo, handleReact, openMira, status?.language]);

  const registerCircleChart = useCallback((reg: CircleChartRegistration | null) => {
    circleRegRef.current = reg;
  }, []);

  const handleCirclePreview = useCallback((fromIndex: number, toIndex: number) => {
    const lc = lastCircleRef.current;
    if (!lc) return;
    setCircleRange({ chart: lc.body.chart, series: lc.body.series, fromIndex, toIndex });
    circleRegRef.current?.onSelectRange(lc.body.series, fromIndex, toIndex);
  }, []);

  const handleCircleCommit = useCallback((fromIndex: number, toIndex: number) => {
    const lc = lastCircleRef.current;
    if (!lc || lc.dates.length === 0) return;
    const from = lc.dates[fromIndex];
    const to = lc.dates[toIndex];
    if (!from || !to) return;
    setCircleRange({ chart: lc.body.chart, series: lc.body.series, fromIndex, toIndex });
    circleRegRef.current?.onSelectRange(lc.body.series, fromIndex, toIndex);
    runPoints({ ...lc.body, from, to }, lc.dates, lc.turnId);
  }, [runPoints]);

  const handleCircleBiggest = useCallback(() => {
    const reg = circleRegRef.current;
    if (!reg) return;
    const best = pickBiggestMove(reg.series);
    if (!best) return;
    reg.onSelectRange(best.series, best.fromIndex, best.toIndex);
    setCircleRange({ chart: reg.chart, series: best.series, fromIndex: best.fromIndex, toIndex: best.toIndex });
    runPoints(
      {
        chart: reg.chart,
        series: best.series,
        member_id: viewMode === "member" ? memberId : null,
        from: best.from,
        to: best.to,
        period: reg.period,
        ...(reg.schemeId ? { scheme_id: reg.schemeId } : {}),
      },
      // The places count along this one line, which may have gaps the chart's own dates do not have.
      reg.series.find(s => s.key === best.series)?.points.map(p => p.at) ?? reg.dates,
      lastCircleRef.current?.turnId,
    );
  }, [runPoints, viewMode, memberId]);

  const handleChangeLanguage = useCallback(
    async (nextLang: Lang) => {
      if (!status || status.language === nextLang || languageBusy) return;
      if (streamingRef.current) {
        pendingLanguageRef.current = nextLang;
        return;
      }
      const prevStatus = status;
      const askAtStart = lastAskRef.current;
      setLanguageBusy(true);
      setStatus({ ...status, language: nextLang });
      try {
        const updated = await setPreferences({ language: nextLang });
        setStatus(updated);
        const done = lastDoneRef.current;
        const doneTurn = done ? turnsRef.current.find(t => t.id === done.turnId) : undefined;
        const hasTaskCard = Boolean(doneTurn?.blocks.some(b => b.type === "action"));
        if (lastAskRef.current === askAtStart && done && doneTurn && !hasTaskCard) {
          if (done.kind === "points") runPoints(done.body, done.dates, done.turnId);
          else runAsk(done.text, done.page, { ...done.again, replace: done.turnId, language: nextLang });
        }
      } catch (err) {
        setStatus(prevStatus);
        showToast(failedWords(err));
      } finally {
        setLanguageBusy(false);
      }
    },
    [status, languageBusy, runAsk, runPoints, showToast, failedWords],
  );

  useEffect(() => {
    if (!streaming && pendingLanguageRef.current) {
      const next = pendingLanguageRef.current;
      pendingLanguageRef.current = null;
      void handleChangeLanguage(next);
    }
  }, [streaming, handleChangeLanguage]);

  /** Data & Privacy changed a permission or a setting. Stopped: nothing of the talk stays on the screen. */
  const takeStatus = useCallback((next: MiraStatus) => {
    setStatus(next);
    setConsentNeeded(!next.consent?.mira);
    if (!next.consent?.mira) {
      handleNewChat();
      setBriefing(null);
      setJobs({});
      setConsentAsk(null);
      setPendingPictureAsk(null);
      if (typeof window !== "undefined" && "caches" in window) {
        void window.caches.delete("mira-share").catch(() => {});
        void window.caches.delete("mira-share-meta").catch(() => {});
      }
      if (typeof navigator !== "undefined" && "serviceWorker" in navigator) {
        void navigator.serviceWorker.getRegistrations?.().then(regs => {
          for (const r of regs) {
            if (r.active?.scriptURL.includes("mira-share-sw.js") || r.installing?.scriptURL.includes("mira-share-sw.js") || r.waiting?.scriptURL.includes("mira-share-sw.js")) {
              void r.unregister();
            }
          }
        }).catch(() => {});
      }
    }
  }, [handleNewChat]);
  const onThreadDeleted = useCallback((deletedId: string | "all") => {
    if (deletedId === "all" || deletedId === threadId) {
      handleNewChat();
    }
  }, [threadId, handleNewChat]);
  const retryStatus = useCallback(() => { setStatusFailed(false); void loadStatus(); }, [loadStatus]);

  const value = useMemo<UseMiraValue>(
    () => ({
      status,
      briefing,
      openMira,
      close,
      isOpen,
      activeSheet,
      closeSheet,
      fromBriefing,
      showHome: setPhoneHome,
      onPhoneOpen,
      circleRange,
      setCircleRange,
      registerCircleChart,
      setLanguage: handleChangeLanguage,
      off: notEnabled,
      promisesVersion,
      statusFailed,
      retryStatus,
      takeStatus,
      onThreadDeleted,
    }),
    [status, briefing, openMira, close, isOpen, activeSheet, closeSheet, fromBriefing, circleRange, registerCircleChart, handleChangeLanguage, notEnabled, promisesVersion, statusFailed, retryStatus, takeStatus, onThreadDeleted],
  );

  const popupPortal =
    popupOpen && briefing && !isOpen
      ? createPortal(
          <MiraErrorBoundary fallback={() => null} onError={() => setPopupOpen(false)}>
            <div className="mira-shot mira-app">
              <div className="mira-stage">
                <BriefingPopup
                  briefing={briefing}
                  language={status?.language ?? "en"}
                  onAction={fromBriefing}
                  onClose={() => setPopupOpen(false)}
                />
              </div>
            </div>
          </MiraErrorBoundary>,
          document.body,
        )
      : null;

  const toastPortal = toast
    ? createPortal(
        <div className="mira-shot mira-app">
          <div className="mira-stage">
            <Toast toast={toast} language={status?.language} />
          </div>
        </div>,
        document.body,
      )
    : null;

  return (
    <MiraContext.Provider value={value}>
      {children}
      <DropAnywhere
        enabled={isOpen && Boolean(status?.enabled) && !consentNeeded}
        language={status?.language ?? "en"}
        onFiles={files => void takeFiles(files)}
        onError={msg => showToast(msg)}
      />
      {popupPortal}
      {toastPortal}
      {isOpen && activeSheet !== "lives" && (
        <MiraErrorBoundary
          fallback={reset => {
            const fallbackNode = (
              <div className="mira-shot mira-app">
                <div className="mira-stage">
                  <aside className="mira-mp mira-nw" aria-label={copy.panelAriaLabel}>
                    <PanelHeader
                      language={status?.language ?? "en"}
                      voiceEnabled={false}
                      onNewChat={() => { handleNewChat(); reset(); }}
                      onClose={() => { reset(); close(); }}
                    />
                    <div className="mira-body">
                      <div className="mira-miss">{copy.streamFailedText}</div>
                      <div className="mira-lgb">
                        <button
                          type="button"
                          className="mira-pl mira-s"
                          onClick={() => { handleNewChat(); reset(); }}
                        >
                          {copy.newChat}
                        </button>
                      </div>
                    </div>
                  </aside>
                </div>
              </div>
            );
            return typeof document !== "undefined" ? createPortal(fallbackNode, document.body) : fallbackNode;
          }}
        >
          <Suspense fallback={null}>
            <LazyMiraPanel
            status={status}
            language={status?.language ?? "en"}
            chips={currentChips}
            briefing={briefing}
            turns={turns}
            streaming={streaming}
            suggestions={suggestionsFor(currentChips[0].key, copy)}
            steps={steps}
            pendingQuestion={pendingQuestion}
            streamError={streamError}
            scopeNotice={scopeNotice}
            consentNeeded={consentNeeded}
            highlight={activeHighlight}
            lastCircle={lastCircle}
            onCircleSliderPreview={handleCirclePreview}
            onCircleSliderCommit={handleCircleCommit}
            onCircleBiggest={handleCircleBiggest}
            onDismissHighlight={() => setActiveHighlight(null)}
            onMissingHighlight={() => {
              setActiveHighlight(null);
              showToast(copy.pointerMissingCard);
            }}
            onClose={close}
            onNewChat={handleNewChat}
            onAsk={(text, again) => runAsk(text, undefined, again)}
            onStop={() => {
              abortRef.current?.abort();
              lastAskRef.current = null;
              setStreaming(false);
              setPendingQuestion(null);
            }}
            onRetry={() => {
              const last = lastAskRef.current;
              if (!last) return;
              if (last.kind === "ask") runAsk(...last.args);
              else runPoints(last.body, last.dates, last.replaceTurnId);
            }}
            onReact={handleReact}
            onChangeMemory={handleChangeMemory}
            onNavigate={goTo}
            onOpenSheet={openSheet}
            onConsentAgreed={next => {
              setStatus(next);
              setConsentNeeded(!next.consent?.mira);
            }}
            onChangeLanguage={handleChangeLanguage}
            languageBusy={languageBusy}
            onShowToast={text => showToast(text)}
            jobs={jobs}
            activeJob={activeJob}
            readOnDeviceJobs={readOnDeviceJobs}
            onJobUpdate={updateJob}
            onJobDone={handleJobDone}
            onJobUndone={handleJobUndone}
            onJobAction={handleJobAction}
            onFiles={files => void takeFiles(files)}
            pendingPictureAsk={pendingPictureAsk ? { count: pendingPictureAsk.files.length, busy: pendingPictureAsk.busy } : null}
            onConfirmSendPictures={() => void handleConfirmSendPictures()}
            onCancelSendPictures={handleCancelSendPictures}
            takingFiles={takingFiles}
            consentAsk={consentAsk?.key ?? null}
            onConsentAsk={key => setConsentAsk({ key })}
            onConsentAskDone={next => {
              const asked = consentAsk;
              setConsentAsk(null);
              if (next) { setStatus(next); asked?.then?.(); }
              else asked?.dropped?.();
            }}
            focusSignal={focusSignal}
            onPromiseSaved={() => setPromisesVersion(v => v + 1)}
            phone={phone}
            pathname={location.pathname}
            scopeKey={scopeKey}
          />
          </Suspense>
        </MiraErrorBoundary>
      )}
      {isOpen && !consentNeeded && activeSheet && activeSheet !== "lives" && (
        <MiraErrorBoundary key={`${activeSheet}:${sheetId ?? ""}`} fallback={() => null} onError={closeSheet}>
          <Suspense fallback={null}>
            <LazySheetHost
              sheet={activeSheet}
              id={sheetId}
              job={activeJob ?? undefined}
              orderSheet={orderSheet}
              readOnDevice={Boolean(activeJob && readOnDeviceJobs[activeJob.id])}
              memberId={viewMode === "member" ? memberId : null}
              language={status?.language ?? "en"}
              onJobUpdate={updateJob}
              onJobDone={handleJobDone}
              onJobUndone={handleJobUndone}
              onSelectJob={j => setActiveJobId(j.id)}
              onClose={closeSheet}
              onShowToast={text => showToast(text)}
              onPromiseSaved={() => setPromisesVersion(v => v + 1)}
              onDo={d => {
                switch (d.kind) {
                  case "react":
                    void handleReact(d);
                    return;
                  case "sheet":
                    openSheet(d.sheet, d.id);
                    return;
                  case "job":
                    handleJobAction(d.id, d.act);
                    return;
                  case "focus":
                    closeSheet();
                    setFocusSignal(s => s + 1);
                    return;
                  case "ask":
                    closeSheet();
                    runAsk(d.text);
                    return;
                  case "open":
                    closeSheet();
                    goTo(d.href, d.card);
                    return;
                  case "receipt":
                  case "draft":
                    return;   // the sheet itself shows both
                  default: {
                    const _exhaustive: never = d;
                    return _exhaustive;
                  }
                }
              }}
            />
          </Suspense>
        </MiraErrorBoundary>
      )}
    </MiraContext.Provider>
  );
}
