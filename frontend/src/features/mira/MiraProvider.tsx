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
import { MIRA_COPY } from "./copy";
import { askMira, getBriefing, getMiraStatus } from "./miraApi";
import { Toast } from "./Toast";
import type {
  Briefing,
  Chip,
  PageContext,
  Sheet,
  ToastItem,
  Turn,
  UseMiraValue,
} from "./types";

const LazyMiraPanel = lazy(() =>
  import("./MiraPanel").then(m => ({ default: m.MiraPanel })),
);

const DEFAULT_MIRA: UseMiraValue = {
  status: null,
  openMira: () => {},
  close: () => {},
  isOpen: false,
};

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

export function MiraProvider({ children }: { children: ReactNode }) {
  const { viewMode, memberId, scopeKey, selectedMember } = useScope();
  const location = useLocation();
  const navigate = useNavigate();

  const [status, setStatus] = useState<UseMiraValue["status"]>(null);
  const [notEnabled, setNotEnabled] = useState(false);
  const [consentNeeded, setConsentNeeded] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [toast, setToast] = useState<ToastItem | null>(null);
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [threadId, setThreadId] = useState<string | undefined>(undefined);
  const [streaming, setStreaming] = useState(false);
  const [steps, setSteps] = useState<string[]>([]);
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null);
  const [streamError, setStreamError] = useState<string | null>(null);
  const [scopeNotice, setScopeNotice] = useState<string | null>(null);
  const [overridePage, setOverridePage] = useState<Partial<PageContext> | null>(null);
  const [activeHighlight, setActiveHighlight] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const triggerRef = useRef<HTMLElement | null>(null);
  const prevScopeRef = useRef<string>(scopeKey);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getMiraStatus(controller.signal)
      .then(s => {
        setStatus(s);
        setNotEnabled(!s.enabled);
        setConsentNeeded(s.consent?.mira === null);
      })
      .catch(err => {
        if (err instanceof ApiError && err.status === 404) {
          setStatus(null);
          setNotEnabled(true);
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!isOpen || !status?.enabled || consentNeeded) return;
    const controller = new AbortController();
    getBriefing(controller.signal)
      .then(b => setBriefing(b))
      .catch(() => {});
    return () => controller.abort();
  }, [isOpen, status?.enabled, consentNeeded]);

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

  const whoLabel = viewMode === "member" && selectedMember ? selectedMember.name : "the whole family";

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
      setScopeNotice(MIRA_COPY.en.scopeResetNotice.replace("{who}", whoLabel));
    }
  }, [scopeKey, whoLabel, turns.length, streaming, pendingQuestion]);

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
    (text: string, pagePatch?: Partial<PageContext>, overrides?: { memberKey?: string }) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStreaming(true);
      setSteps([]);
      setPendingQuestion(text);
      setStreamError(null);
      setScopeNotice(null);
      setActiveHighlight(null);

      const page: PageContext = {
        route: pagePatch?.route ?? overridePage?.route ?? location.pathname,
        member_id: overrides?.memberKey ?? pagePatch?.member_id ?? memberId,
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
          source: "typed",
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
          setTurns(prev => [...prev, turn]);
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
          setStreamError(err instanceof Error ? err.message : MIRA_COPY.en.streamFailedText);
        });
    },
    [overridePage, location.pathname, memberId, threadId, currentChips, status?.language],
  );

  const openMira = useCallback(
    (o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string }) => {
      if (notEnabled || status === null || !status.enabled) {
        showToast(MIRA_COPY.en.notEnabledToast);
        return;
      }
      if (typeof document !== "undefined") {
        triggerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      }
      setOverridePage(o?.page ?? null);
      setIsOpen(true);
      if (o?.ask) {
        runAsk(o.ask, o.page);
      }
    },
    [notEnabled, status, showToast, runAsk],
  );

  const close = useCallback(() => {
    abortRef.current?.abort();
    setIsOpen(false);
    setStreaming(false);
    setActiveHighlight(null);
    triggerRef.current?.focus?.();
  }, []);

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

  const value = useMemo<UseMiraValue>(
    () => ({ status, openMira, close, isOpen }),
    [status, openMira, close, isOpen],
  );

  const toastPortal = toast
    ? createPortal(
        <div className="mira-shot mira-app">
          <Toast toast={toast} />
        </div>,
        document.body,
      )
    : null;

  return (
    <MiraContext.Provider value={value}>
      {children}
      {toastPortal}
      {isOpen && (
        <Suspense fallback={null}>
          <LazyMiraPanel
            status={status}
            language={status?.language ?? "en"}
            chips={currentChips}
            briefing={briefing}
            turns={turns}
            streaming={streaming}
            steps={steps}
            pendingQuestion={pendingQuestion}
            streamError={streamError}
            scopeNotice={scopeNotice}
            consentNeeded={consentNeeded}
            highlight={activeHighlight}
            onClose={close}
            onNewChat={handleNewChat}
            onAsk={(text, overrides) => runAsk(text, undefined, overrides)}
            onStop={() => {
              abortRef.current?.abort();
              setStreaming(false);
              setPendingQuestion(null);
            }}
            onRetry={() => {
              if (pendingQuestion) runAsk(pendingQuestion);
            }}
            onNavigate={(href, card) => {
              void navigate(href);
              if (card) setActiveHighlight(card);
            }}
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
