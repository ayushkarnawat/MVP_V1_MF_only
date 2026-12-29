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
import { BriefingPopup } from "./BriefingPopup";
import { MIRA_COPY } from "./copy";
import { askMira, getBriefing, getMiraStatus, sendReaction } from "./miraApi";
import { Toast } from "./Toast";
import type { AskAgain } from "./MiraPanel";
import type { Briefing, Chip, Do, Lang, MiraStatus, PageContext, Sheet, Turn } from "./types";
import type { ToastItem, UseMiraValue } from "./uiTypes";

const LazyMiraPanel = lazy(() =>
  import("./MiraPanel").then(m => ({ default: m.MiraPanel })),
);

const DEFAULT_MIRA: UseMiraValue = {
  status: null,
  briefing: null,
  openMira: () => {},
  close: () => {},
  isOpen: false,
  activeSheet: null,
  closeSheet: () => {},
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

function pageLabelFromRoute(route: string): string {
  if (route.includes("tax-and-gains")) return "Tax & Gains";
  if (route.includes("what-if")) return "What-If";
  if (route.includes("overlap")) return "Overlap";
  if (route.includes("vault")) return "Vault";
  if (route.includes("planning")) return "Planning";
  if (route.includes("mutual-funds")) return "Overview";
  return "Home";
}

function suggestionsFor(route: string, copy: (typeof MIRA_COPY)["en"]): readonly string[] {
  const page = (["tax", "overlap", "vault", "planning", "mutual-funds"] as const).find(key => route.includes(key));
  return page ? copy.pageSuggestions[page] : copy.defaultSuggestions;
}

export function MiraProvider({ children }: { children: ReactNode }) {
  const { viewMode, memberId, scopeKey, selectedMember } = useScope();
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

  const abortRef = useRef<AbortController | null>(null);
  const lastAskRef = useRef<[string, Partial<PageContext>?, AskAgain?] | null>(null);
  const triggerRef = useRef<HTMLElement | null>(null);
  const prevScopeRef = useRef<string>(scopeKey);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadStatus = useCallback(async (signal?: AbortSignal): Promise<MiraStatus | "off" | null> => {
    try {
      const found = await getMiraStatus(signal);
      if (signal?.aborted) return null;
      setStatus(found);
      setNotEnabled(!found.enabled);
      setConsentNeeded(!found.consent?.mira);
      return found.enabled ? found : "off";
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 404)) return null;
      setNotEnabled(true);
      return "off";
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadStatus(controller.signal);
    return () => controller.abort();
  }, [loadStatus]);

  // Another page: the page Mira was opened with no longer counts.
  useEffect(() => setOverridePage(null), [location.pathname]);

  const onHome = isHomePath(location.pathname);

  useEffect(() => {
    if ((!isOpen && !onHome) || !status?.enabled || consentNeeded) return;
    const controller = new AbortController();
    getBriefing(controller.signal)
      .then(b => setBriefing(b))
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
    if (hadConversation) {
      setScopeNotice(copy.scopeResetNotice.replace("{who}", whoLabel));
    }
  }, [scopeKey, whoLabel, turns.length, streaming, pendingQuestion, copy]);

  const showToast = useCallback((text: string, onUndo?: () => void) => {
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    setToast({ text, onUndo });
    toastTimerRef.current = setTimeout(() => setToast(null), 5000);
  }, []);

  const currentChips = useMemo<Chip[]>(() => {
    const route = overridePage?.route ?? location.pathname;
    return [
      { kind: "page", key: route, label: pageLabelFromRoute(route) },
      {
        kind: "person",
        key: viewMode === "member" && memberId ? memberId : "family",
        label: whoLabel,
      },
      ...(overridePage?.period ? [{ kind: "period" as const, key: overridePage.period, label: overridePage.period }] : []),
    ];
  }, [overridePage, location.pathname, viewMode, memberId, whoLabel]);

  const runAsk = useCallback(
    (text: string, pagePatch?: Partial<PageContext>, again?: AskAgain) => {
      lastAskRef.current = [text, pagePatch, again];
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStreaming(true);
      setSteps([]);
      // With a replacement the old figures stay until the new ones come.
      setPendingQuestion(again ? null : text);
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
          thread_id: threadId,
          chips: currentChips,
          page,
          language: status?.language ?? "en",
          source: again ? "button" : "typed",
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
          setTurns(prev => (again ? prev.map(old => (old.id === again.replace ? turn : old)) : [...prev, turn]));
          setThreadId(turn.thread_id);
          setStreaming(false);
          setPendingQuestion(null);
          setSteps([]);
          setActiveHighlight(turn.highlight);
        })
        .catch(err => {
          if (controller.signal.aborted) return;
          setStreaming(false);
          if (err instanceof ApiError && err.status === 403) {
            setConsentNeeded(true);
            setPendingQuestion(null);
            return;
          }
          setPendingQuestion(text);
          // The server's own sentence is ready to show. Asking again cannot help with a daily limit or a long question.
          const said = err instanceof ApiError ? (err.payload as { code?: string; message?: string } | null) : null;
          setStreamError(said?.code && said.message
            ? { text: said.message, retry: said.code !== "limit_reached" && said.code !== "too_long" }
            : { text: copy.streamFailedText, retry: true });
        });
    },
    [overridePage, location.pathname, viewMode, memberId, threadId, currentChips, status?.language, copy],
  );

  const openMira = useCallback(
    (o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string }) => {
      const open = () => {
        triggerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        setOverridePage(o?.page ?? null);
        setActiveSheet(o?.sheet ?? null);
        setIsOpen(true);
        if (o?.ask) runAsk(o.ask, o.page);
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
    [notEnabled, status, showToast, runAsk, loadStatus, copy],
  );

  const closeSheet = useCallback(() => {
    setActiveSheet(null);
    setIsOpen(false);
  }, []);

  const close = useCallback(() => {
    abortRef.current?.abort();
    setIsOpen(false);
    setActiveSheet(null);
    setStreaming(false);
    setPendingQuestion(null);
    setActiveHighlight(null);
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
    abortRef.current?.abort();
    setTurns([]);
    setThreadId(undefined);
    setStreaming(false);
    setSteps([]);
    setPendingQuestion(null);
    setStreamError(null);
    setScopeNotice(null);
    setActiveHighlight(null);
  }, []);

  const handlePopupAction = useCallback(
    (d: Do) => {
      setPopupOpen(false);
      if (d.kind === "react") {
        void sendReaction({ target: d.target, id: d.id, value: d.value }).catch(() => {});
        if (d.value === "not_useful") {
          showToast(copy.notUsefulToast);
        }
        return;
      }
      if (briefing) {
        const bTurn = briefingToTurn(briefing, status?.language ?? "en", copy.briefingTitle);
        setTurns(prev => (prev.some(t => t.id === "briefing") ? prev : [bTurn, ...prev]));
      }
      if (d.kind === "ask") {
        openMira({ ask: d.text });
      } else if (d.kind === "focus") {
        openMira();
      } else if (d.kind === "open") {
        openMira({ page: { route: d.href, card: d.card } });
      }
    },
    [briefing, copy.briefingTitle, copy.notUsefulToast, openMira, showToast, status?.language],
  );

  const handleReact = useCallback(
    (d: Extract<Do, { kind: "react" }>) => {
      void sendReaction({ target: d.target, id: d.id, value: d.value }).catch(() => {});
      if (d.target === "memory") {
        showToast(d.value === "forget" ? copy.memoryForgottenToast : copy.memoryConfirmedToast, () => {
          void sendReaction({ target: d.target, id: d.id, value: "undo" }).catch(() => {});
        });
      } else if (d.target === "suggestion") {
        showToast(copy.suggestionNotedToast);
      }
    },
    [copy.memoryConfirmedToast, copy.memoryForgottenToast, copy.suggestionNotedToast, showToast],
  );

  const value = useMemo<UseMiraValue>(
    () => ({ status, briefing, openMira, close, isOpen, activeSheet, closeSheet }),
    [status, briefing, openMira, close, isOpen, activeSheet, closeSheet],
  );

  const popupPortal =
    popupOpen && briefing && !isOpen
      ? createPortal(
          <div className="mira-shot mira-app">
            <div className="mira-stage">
              <BriefingPopup
                briefing={briefing}
                language={status?.language ?? "en"}
                onAction={handlePopupAction}
                onClose={() => setPopupOpen(false)}
              />
            </div>
          </div>,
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
      {popupPortal}
      {toastPortal}
      {isOpen && activeSheet !== "lives" && (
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
            onClose={close}
            onNewChat={handleNewChat}
            onAsk={(text, again) => runAsk(text, undefined, again)}
            onStop={() => {
              abortRef.current?.abort();
              setStreaming(false);
              setPendingQuestion(null);
            }}
            onRetry={() => {
              if (lastAskRef.current) runAsk(...lastAskRef.current);
            }}
            onReact={handleReact}
            onNavigate={(href, card) => {
              void navigate(href);
              if (card) setActiveHighlight(card);
            }}
            onOpenSheet={sheet => setActiveSheet(sheet)}
            onOpenPrivacy={() => {
              close();
              void navigate("/profile/data-privacy");
            }}
          />
        </Suspense>
      )}
    </MiraContext.Provider>
  );
}
