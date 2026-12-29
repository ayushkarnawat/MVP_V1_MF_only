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
import type { AskAgain } from "./MiraPanel";
import type {
  Briefing,
  Chip,
  MiraStatus,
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
  const copy = MIRA_COPY[status?.language ?? "en"];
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
          setStreamError(copy.streamFailedText);
        });
    },
    [overridePage, location.pathname, viewMode, memberId, threadId, currentChips, status?.language, copy],
  );

  const openMira = useCallback(
    (o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string }) => {
      const open = () => {
        triggerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        setOverridePage(o?.page ?? null);
        setIsOpen(true);
        if (o?.ask) runAsk(o.ask, o.page);
      };
      if (notEnabled) showToast(copy.notEnabledToast);
      else if (status) open();
      // Still loading, or the first try failed: ask once more before saying anything.
      else void loadStatus().then(found => {
        if (found === "off") showToast(copy.notEnabledToast);
        else if (found) open();
        else showToast(copy.streamFailedText);
      });
    },
    [notEnabled, status, showToast, runAsk, loadStatus, copy],
  );

  const close = useCallback(() => {
    abortRef.current?.abort();
    setIsOpen(false);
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

  const value = useMemo<UseMiraValue>(
    () => ({ status, openMira, close, isOpen }),
    [status, openMira, close, isOpen],
  );

  const toastPortal = toast
    ? createPortal(
        <div className="mira-shot mira-app">
          <Toast toast={toast} language={status?.language} />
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
            onAsk={(text, again) => runAsk(text, undefined, again)}
            onStop={() => {
              abortRef.current?.abort();
              setStreaming(false);
              setPendingQuestion(null);
            }}
            onRetry={() => {
              if (lastAskRef.current) runAsk(...lastAskRef.current);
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
