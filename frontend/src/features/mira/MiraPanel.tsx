import { useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { createPortal } from "react-dom";
import { ApiError } from "../../lib/apiClient";
import { paths } from "../../shell/nav/paths";
import { AnswerBlocks } from "./AnswerBlocks";
import { DraftCard } from "./DraftCard";
import type { SendReact } from "./KnowsAboutYou";
import type { Again } from "./blocks/Chart";
import { Composer } from "./Composer";
import { ConsentAsk, saidOr } from "./ConsentAsk";
import { ConsentView } from "./ConsentView";
import { ContextChips } from "./ContextChips";
import { MIRA_COPY } from "./copy";
import { Feedback } from "./Feedback";
import { canMiraGo, findGoTarget } from "./pointer/path";
import { Pointer } from "./pointer/Pointer";
import { getReceipt, postVoice, saveReceiptPdf, type PointsIn } from "./miraApi";
import { LanguageMenu } from "./LanguageMenu";
import { JobCard } from "./jobs/JobCard";
import { PanelHeader } from "./PanelHeader";
import { MiraSettings } from "./settings/MiraSettings";
import { savePromiseOnce } from "./promises/savePromiseOnce";
import { ReceiptSheet } from "./ReceiptSheet";
import { StartView } from "./StartView";
import { StepsLine } from "./StepsLine";
import { Talk } from "./Talk";
import { Heard } from "./voice/Heard";
import { speakAnswer, stopSpeaking } from "./voice/speak";
import { TalkButton } from "./voice/TalkButton";
import { VoiceChat } from "./voice/VoiceChat";
import type { Briefing, Chip, ConsentKey, Do, Job, Lang, MiraStatus, Receipt, Turn, Sheet } from "./types";

/** The same question once more, for another person or another slider value. The new answer takes the old one's place. */
export interface AskAgain extends Again {
  replace?: string;
  source?: "typed" | "voice" | "button";
  chips?: Chip[];
  language?: Lang;
}

export interface MiraPanelProps {
  status: MiraStatus | null;
  language?: Lang;
  chips: Chip[];
  briefing: Briefing | null;
  turns: Turn[];
  streaming: boolean;
  steps: string[];
  pendingQuestion: string | null;
  streamError: { text: string; retry: boolean } | null;
  suggestions?: readonly string[];
  scopeNotice: string | null;
  consentNeeded: boolean;
  highlight: string | null;
  lastCircle?: { body: PointsIn; dates: string[]; turnId: string } | null;
  onCircleSliderPreview?: (fromIndex: number, toIndex: number) => void;
  onCircleSliderCommit?: (fromIndex: number, toIndex: number) => void;
  onCircleBiggest?: () => void;
  onDismissHighlight?: () => void;
  onMissingHighlight?: () => void;
  onClose: () => void;
  onNewChat: () => void;
  onAsk: (text: string, again?: AskAgain) => void;
  onStop: () => void;
  onRetry: () => void;
  onReact: SendReact;
  onChangeMemory: (id: string, text: string) => Promise<boolean>;
  onNavigate?: (href: string, card?: string) => void;
  onOpenSheet?: (sheet: Sheet, id?: string) => void;
  onConsentAgreed?: (status: MiraStatus) => void;
  onChangeLanguage?: (language: Lang) => void;
  languageBusy?: boolean;
  onShowToast?: (text: string) => void;
  jobs?: Record<string, Job>;
  activeJob?: Job | null;
  readOnDeviceJobs?: Record<string, boolean>;
  onJobUpdate?: (job: Job) => void;
  onJobDone?: (job: Job) => void;
  onJobUndone?: (job: Job) => void;
  onJobAction?: (id: string, act: "confirm" | "undo" | "cancel") => void;
  onFiles?: (files: File[]) => void;
  pendingPictureAsk?: { count: number; busy: boolean } | null;
  onConfirmSendPictures?: () => void;
  onCancelSendPictures?: () => void;
  takingFiles?: boolean;
  consentAsk?: ConsentKey | null;
  onConsentAsk?: (key: ConsentKey) => void;
  /** null: the person said not now. */
  onConsentAskDone?: (status: MiraStatus | null) => void;
  focusSignal?: number;
  onPromiseSaved?: () => void;
  /** The phone app has no Data & Privacy page, so Mira shows its own settings here. */
  phone?: boolean;
  pathname?: string;
  scopeKey?: string;
}

function download(file: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export function MiraPanel({
  status,
  language = "en",
  chips,
  briefing,
  turns,
  streaming,
  steps,
  pendingQuestion,
  streamError,
  suggestions,
  scopeNotice,
  consentNeeded,
  highlight,
  lastCircle,
  onCircleSliderPreview,
  onCircleSliderCommit,
  onCircleBiggest,
  onDismissHighlight,
  onMissingHighlight,
  onClose,
  onNewChat,
  onAsk,
  onStop,
  onRetry,
  onReact,
  onChangeMemory,
  onNavigate,
  onOpenSheet,
  onConsentAgreed,
  onChangeLanguage,
  languageBusy = false,
  onShowToast,
  jobs,
  activeJob = null,
  readOnDeviceJobs,
  onJobUpdate,
  onJobDone,
  onJobUndone,
  onJobAction,
  onFiles,
  pendingPictureAsk = null,
  onConfirmSendPictures,
  onCancelSendPictures,
  takingFiles = false,
  consentAsk = null,
  onConsentAsk,
  onConsentAskDone,
  focusSignal = 0,
  onPromiseSaved,
  phone = false,
  pathname,
  scopeKey,
}: MiraPanelProps) {
  const copy = MIRA_COPY[language];
  const [draft, setDraft] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [voiceChatOpen, setVoiceChatOpen] = useState(false);
  const [heardDraft, setHeardDraft] = useState<{ text: string; chips: Chip[] } | null>(null);
  const [micDenied, setMicDenied] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [readingVoice, setReadingVoice] = useState(false);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [speakingTurnId, setSpeakingTurnId] = useState<string | null>(null);
  const voiceAbortRef = useRef<AbortController | null>(null);
  const talkCancelRef = useRef<(() => void) | null>(null);
  const prevPathnameRef = useRef(pathname);
  const prevScopeKeyRef = useRef(scopeKey);
  const [receiptState, setReceiptState] = useState<{
    id: string;
    data: Receipt | null;
    loading: boolean;
    error: string | null;
    savingPdf: boolean;
  } | null>(null);

  const [folded, setFolded] = useState<string[]>([]);
  const [draftCard, setDraftCard] = useState<{ at: number; title: string; text: string } | null>(null);
  const [goNotice, setGoNotice] = useState<string | null>(null);
  const [circleDraft, setCircleDraft] = useState<{ turnId: string; from: number; to: number } | null>(null);
  const circleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const belowRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => () => {
    if (circleTimerRef.current) clearTimeout(circleTimerRef.current);
  }, []);

  useEffect(() => {
    if (!highlight) setGoNotice(null);
  }, [highlight]);

  useEffect(() => {
    if (!lastCircle) {
      setCircleDraft(null);
      return;
    }
    const fIdx = Math.max(0, lastCircle.dates.indexOf(lastCircle.body.from));
    const tIdx = Math.max(fIdx, lastCircle.dates.indexOf(lastCircle.body.to));
    setCircleDraft({ turnId: lastCircle.turnId, from: fIdx, to: tIdx });
  }, [lastCircle]);

  // Before the panel is painted, so that an Escape right after opening is not missed.
  useLayoutEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      // A dialog or menu of the page beside Mira closes first.
      const elsewhere = document.activeElement?.closest('[role="dialog"], [role="menu"], [role="listbox"]');
      if (e.key === "Escape" && !receiptState && !e.defaultPrevented && !elsewhere) {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, receiptState]);

  const endVoice = useCallback(() => {
    talkCancelRef.current?.();
    setIsRecording(false);
    voiceAbortRef.current?.abort();
    voiceAbortRef.current = null;
    setReadingVoice(false);
    stopSpeaking();
    setSpeakingTurnId(null);
    setVoiceChatOpen(false);
    setHeardDraft(null);
    setVoiceError(null);
  }, []);

  useEffect(() => {
    if (prevPathnameRef.current !== pathname) {
      prevPathnameRef.current = pathname;
      endVoice();
    }
  }, [pathname, endVoice]);

  useEffect(() => {
    if (prevScopeKeyRef.current !== scopeKey) {
      prevScopeKeyRef.current = scopeKey;
      endVoice();
    }
  }, [scopeKey, endVoice]);

  useEffect(() => {
    const onVisibility = () => {
      if (document.hidden) endVoice();
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      endVoice();
    };
  }, [endVoice]);

  useEffect(() => {
    if (streaming || pendingQuestion) setHeardDraft(null);
  }, [streaming, pendingQuestion]);

  // The box is ready to type in. On a phone this would open the keyboard over the answer, so not there.
  useEffect(() => {
    if (window.matchMedia?.("(max-width: 767px)").matches) return;
    inputRef.current?.focus();
  }, []);

  useEffect(() => {
    if (focusSignal > 0) {
      inputRef.current?.focus();
    }
  }, [focusSignal]);

  const latestTurn = turns.length > 0 ? turns[turns.length - 1] : null;
  const liveAnnouncement = latestTurn ? latestTurn.blocks.map(b => b.plain).join(" ") : "";

  const tryMiraGo = () => {
    if (!highlight) return false;
    const cardEl =
      [...document.querySelectorAll<HTMLElement>("[data-mira-card]")].find(
        el => el.dataset.miraCard === highlight,
      ) ?? null;
    const target = findGoTarget(cardEl);
    if (target && canMiraGo(target)) {
      setGoNotice(null);
      onDismissHighlight?.();
      target.click();
      return true;
    }
    setGoNotice(copy.pointerPressItYourself);
    return true;
  };

  const ask = (text: string, again?: AskAgain) => {
    setHeardDraft(null);
    // A newer question wins over a voice that is still being read.
    voiceAbortRef.current?.abort();
    voiceAbortRef.current = null;
    setReadingVoice(false);
    onAsk(text, again);
  };

  const handleAction = (d: Do, at?: number, label?: string) => {
    if (highlight && (label?.trim().toLowerCase() === "go" || label?.trim() === "चलो")) {
      tryMiraGo();
      return;
    }
    switch (d.kind) {
      case "ask":
        ask(d.text);
        return;
      case "focus":
        inputRef.current?.focus();
        return;
      case "open":
        onNavigate?.(d.href, d.card);
        return;
      case "react": {
        const turn = at === undefined ? undefined : turns[at];
        void onReact(d).then(done => {
          if (done && turn && d.target === "turn" && d.value === "both_right") setFolded(prev => [...prev, turn.id]);
        });
        return;
      }
      case "draft":
        setDraftCard({ at: at ?? turns.length - 1, title: d.title, text: d.text });
        return;
      case "sheet":
        if (d.sheet === "promises") {
          if (d.id) {
            void savePromiseOnce(d.id)
              .then(() => {
                onPromiseSaved?.();
                onShowToast?.(copy.pitchSavedToast);
              })
              .catch(err => {
                const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
                onShowToast?.(said ?? copy.streamFailedText);
              });
          } else {
            onNavigate?.(paths.mutualFunds.vaultPromises());
          }
          return;
        }
        onOpenSheet?.(d.sheet, d.id);
        return;
      case "receipt":
        setReceiptState({ id: d.id, data: null, loading: true, error: null, savingPdf: false });
        void getReceipt(d.id)
          .then(data => setReceiptState(prev => (prev && prev.id === d.id ? { ...prev, data, loading: false } : prev)))
          .catch(() => setReceiptState(prev => (prev && prev.id === d.id ? { ...prev, loading: false, error: copy.receiptFailed } : prev)));
        return;
      case "job":
        onJobAction?.(d.id, d.act);
        return;
      default: {
        const _exhaustive: never = d;
        return _exhaustive;
      }
    }
  };

  const handleSavePdf = (id: string) => {
    setReceiptState(prev => (prev && prev.id === id ? { ...prev, savingPdf: true } : prev));
    void saveReceiptPdf(id)
      .then(file => download(file, "mira-working.pdf"))
      .catch(() => setReceiptState(prev => (prev && prev.id === id ? { ...prev, error: copy.receiptFailed } : prev)))
      .finally(() => setReceiptState(prev => (prev && prev.id === id ? { ...prev, savingPdf: false } : prev)));
  };

  const handleSend = (text: string) => {
    const trimmed = text.trim();
    const lower = trimmed.toLowerCase();
    if (highlight && (lower === "go" || lower === "open it" || trimmed === "चलो")) {
      setDraft("");
      tryMiraGo();
      return;
    }
    setDraft("");
    ask(text);
  };

  const handleCircleSlider = (which: "from" | "to", val: number) => {
    if (!lastCircle || lastCircle.dates.length === 0) return;
    const maxIdx = lastCircle.dates.length - 1;
    const curFrom = circleDraft?.turnId === lastCircle.turnId
      ? circleDraft.from
      : Math.max(0, lastCircle.dates.indexOf(lastCircle.body.from));
    const curTo = circleDraft?.turnId === lastCircle.turnId
      ? circleDraft.to
      : Math.max(curFrom, lastCircle.dates.indexOf(lastCircle.body.to));
    const nextFrom = which === "from" ? Math.max(0, Math.min(val, curTo)) : curFrom;
    const nextTo = which === "to" ? Math.min(maxIdx, Math.max(val, curFrom)) : curTo;
    setCircleDraft({ turnId: lastCircle.turnId, from: nextFrom, to: nextTo });
    onCircleSliderPreview?.(nextFrom, nextTo);
    if (circleTimerRef.current) clearTimeout(circleTimerRef.current);
    circleTimerRef.current = setTimeout(() => {
      circleTimerRef.current = null;
      onCircleSliderCommit?.(nextFrom, nextTo);
    }, 300);
  };

  // Stable, or the talk button would take a new function for a reason to stop recording.
  const handleRecordingChange = useCallback((recording: boolean) => {
    setIsRecording(recording);
    if (!recording) return;
    setHeardDraft(null);      // speaking again replaces what was heard before
    setMicDenied(false);
    setVoiceError(null);
    stopSpeaking();           // Mira's own voice must not end up in the recording
    setSpeakingTurnId(null);
  }, []);

  const handleRecorded = (blob: Blob) => {
    setMicDenied(false);
    setVoiceError(null);
    setReadingVoice(true);
    voiceAbortRef.current?.abort();
    const controller = new AbortController();
    voiceAbortRef.current = controller;
    void postVoice(blob, controller.signal)
      .then(res => {
        if (controller.signal.aborted) return;
        setReadingVoice(false);
        if (voiceChatOpen) {
          ask(res.text, { source: "voice", chips: res.chips });
        } else {
          setHeardDraft({ text: res.text, chips: res.chips });
        }
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        setReadingVoice(false);
        if (err instanceof DOMException && err.name === "AbortError") return;
        if (voiceChatOpen) {
          setVoiceError(saidOr(err, copy.voiceFailed));
        } else {
          onShowToast?.(saidOr(err, copy.voiceFailed));
        }
      });
  };

  const handleReadAloud = (turn: Turn) => {
    if (speakingTurnId === turn.id) {
      stopSpeaking();
      setSpeakingTurnId(null);
      return;
    }
    const text = turn.blocks.map(b => b.plain).join(" ");
    if (!text.trim()) return;
    setSpeakingTurnId(turn.id);   // at once, so a second tap stops it and does not ask again
    void speakAnswer({
      text,
      turnId: turn.id,
      language: turn.language ?? language,
      onStart: () => setSpeakingTurnId(turn.id),
      onEnd: () => setSpeakingTurnId(prev => (prev === turn.id ? null : prev)),
      onError: () => {
        setSpeakingTurnId(prev => (prev === turn.id ? null : prev));
        onShowToast?.(copy.streamFailedText);
      },
    });
  };

  const canRecord =
    typeof MediaRecorder !== "undefined" &&
    typeof navigator !== "undefined" &&
    Boolean(navigator.mediaDevices?.getUserMedia);
  const voiceEnabled = Boolean(status?.voice) && canRecord;
  const voiceOffered = !voiceEnabled && canRecord && !consentNeeded && Boolean(status?.offer?.includes("mira_voice"));
  const micShown = voiceEnabled || voiceOffered;

  // What is asked or heard stands under the answers, so bring it into view.
  const below = Boolean(heardDraft || micDenied || consentAsk || takingFiles || pendingPictureAsk);
  useEffect(() => {
    if (below) belowRef.current?.scrollIntoView?.({ block: "nearest" });
  }, [below]);
  const answerJobs = { jobs, readOnDeviceJobs, onJobUpdate, onJobDone, onJobUndone };
  const placeholder = voiceChatOpen
    ? copy.voiceChatInputPlaceholder
    : turns.length > 0
      ? copy.followUpPlaceholder
      : micShown
        ? copy.talkPlaceholder
        : copy.askPlaceholder;

  const content = (
    <div className="mira-shot mira-app">
      <div className="mira-stage">
        <Pointer card={highlight} onDismiss={onDismissHighlight} onMissing={onMissingHighlight} />
        <aside className="mira-mp mira-nw" aria-label={copy.panelAriaLabel} lang={language === "hi" ? "hi" : undefined}>
          <PanelHeader
            language={language}
            testVersion={latestTurn?.test_version ?? false}
            voiceEnabled={micShown}
            onVoice={() => {
              if (voiceOffered) { onConsentAsk?.("mira_voice"); return; }
              if (!voiceEnabled) return;
              if (voiceChatOpen) {
                endVoice();
              } else {
                stopSpeaking();
                setSpeakingTurnId(null);
                setHeardDraft(null);
                setSettingsOpen(false);
                setVoiceChatOpen(true);
              }
            }}
            onNewChat={() => {
              endVoice();
              setSettingsOpen(false);
              onNewChat();
            }}
            onClose={() => {
              endVoice();
              onClose();
            }}
          />
          {phone && settingsOpen ? (
            <div className="mira-body">
              <MiraSettings />
              <div className="mira-lgb" style={{ marginTop: 16 }}>
                <button type="button" className="mira-pl" onClick={() => setSettingsOpen(false)}>{copy.receiptClose}</button>
              </div>
            </div>
          ) : voiceChatOpen && voiceEnabled ? (
            <VoiceChat
              language={language}
              turns={turns}
              listening={isRecording}
              reading={readingVoice}
              streaming={streaming}
              steps={steps}
              pendingQuestion={pendingQuestion}
              streamError={streamError}
              voiceError={micDenied ? copy.micDeniedText : voiceError}
              pendingPictureAsk={pendingPictureAsk}
              onConfirmSendPictures={onConfirmSendPictures}
              onCancelSendPictures={onCancelSendPictures}
              jobs={answerJobs}
              onAgain={(turn, chosen) => onAsk(turn.question, { ...chosen, replace: turn.id })}
              onAction={(d, index, label) => handleAction(d, index, label)}
              onRetry={onRetry}
              onEnd={endVoice}
              onAsk={text => ask(text)}
            />
          ) : (
            <>
              <ContextChips
                chips={chips}
                language={language}
                languageMenu={
                  <LanguageMenu
                    language={language}
                    busy={languageBusy}
                    onChange={onChangeLanguage}
                  />
                }
              />
              <div className="mira-body">
                <div aria-live="polite" className="mira-vh">
                  {liveAnnouncement}
                </div>
                {scopeNotice && <p className="mira-sm">{scopeNotice}</p>}
                {consentNeeded ? (
              <ConsentView
                language={language}
                userName={status?.name || "there"}
                onAgreed={next => onConsentAgreed?.(next)}
                onDecline={onClose}
                onShowToast={onShowToast}
              />
            ) : turns.length === 0 && !streaming && !pendingQuestion && !activeJob && !pendingPictureAsk ? (
              <StartView
                language={language}
                userName={status?.name || "there"}
                briefing={briefing}
                suggestions={suggestions}
                onAsk={q => ask(q)}
                onBriefingRow={row => handleAction(row.actions?.[0]?.do ?? { kind: "ask", text: row.label })}
              />
            ) : (
              <>
                {turns.map((turn, index) => {
                  const act = (d: Do, label?: string) => handleAction(d, index, label);
                  const busy = streaming && pendingQuestion !== null;
                  const again = (chosen: Again) => onAsk(turn.question, { ...chosen, replace: turn.id });
                  const showCircleSliders = Boolean(lastCircle && turn.id === lastCircle.turnId && lastCircle.dates.length > 0);
                  const circleDates = showCircleSliders && lastCircle ? lastCircle.dates : [];
                  const maxIdx = Math.max(0, circleDates.length - 1);
                  const fromIdx = showCircleSliders && lastCircle
                    ? (circleDraft?.turnId === lastCircle.turnId ? circleDraft.from : Math.max(0, circleDates.indexOf(lastCircle.body.from)))
                    : 0;
                  const toIdx = showCircleSliders && lastCircle
                    ? (circleDraft?.turnId === lastCircle.turnId ? circleDraft.to : Math.max(fromIdx, circleDates.indexOf(lastCircle.body.to)))
                    : 0;
                  const fromPct = maxIdx > 0 ? (fromIdx / maxIdx) * 100 : 0;
                  const toPct = maxIdx > 0 ? (toIdx / maxIdx) * 100 : 0;
                  return (
                    // By place, not by id: an answer that replaces another keeps its slider and its focus.
                    <div key={index} className="mira-turn">
                      {folded.includes(turn.id) ? (
                        <>
                          {turn.question && <div className="mira-qq">{turn.question}</div>}
                          <p className="mira-sm">{copy.bothRightNoted}</p>
                        </>
                      ) : turn.route === "model" ? (
                        <Talk turns={[turn]} busy={busy} onAgain={again} onAction={act} jobs={answerJobs} />
                      ) : (
                        <>
                          {turn.question && <div className="mira-qq">{turn.question}</div>}
                          <AnswerBlocks
                            blocks={turn.blocks}
                            language={language}
                            onAction={act}
                            busy={busy}
                            onAgain={again}
                            onReact={onReact}
                            onChangeMemory={onChangeMemory}
                            jobs={jobs}
                            readOnDeviceJobs={readOnDeviceJobs}
                            onJobUpdate={onJobUpdate}
                            onJobDone={onJobDone}
                            onJobUndone={onJobUndone}
                          />
                        </>
                      )}
                      {draftCard?.at === index && (
                        <DraftCard title={draftCard.title} text={draftCard.text} language={language} onClose={() => setDraftCard(null)} />
                      )}
                      {showCircleSliders && (
                        <>
                          <h5 style={{ marginTop: 16 }}>{copy.circleMoveEnds}</h5>
                          <div className="mira-grid2">
                            <label>
                              {copy.circleFrom} <b>{circleDates[fromIdx]}</b>
                              <input
                                type="range"
                                min={0}
                                max={maxIdx}
                                value={fromIdx}
                                style={{ "--f": `${fromPct}%`, "--mira-f": `${fromPct}%` } as CSSProperties}
                                onChange={e => handleCircleSlider("from", Number(e.target.value))}
                              />
                            </label>
                            <label>
                              {copy.circleTo} <b>{circleDates[toIdx]}</b>
                              <input
                                type="range"
                                min={0}
                                max={maxIdx}
                                value={toIdx}
                                style={{ "--f": `${toPct}%`, "--mira-f": `${toPct}%` } as CSSProperties}
                                onChange={e => handleCircleSlider("to", Number(e.target.value))}
                              />
                            </label>
                          </div>
                          {onCircleBiggest && (
                            <div className="mira-bt">
                              <button type="button" className="mira-go" onClick={onCircleBiggest}>
                                {copy.circleOneForMe}
                              </button>
                            </div>
                          )}
                        </>
                      )}
                      {turn.id !== "briefing" && !folded.includes(turn.id) && (
                        status?.voice ? (
                          <div className="mira-foot">
                            <Feedback key={turn.id} turnId={turn.id} language={language} />
                            <button
                              type="button"
                              className="mira-pl"
                              aria-pressed={speakingTurnId === turn.id}
                              onClick={() => handleReadAloud(turn)}
                            >
                              {speakingTurnId === turn.id ? copy.stopSpeaking : copy.readAloud}
                            </button>
                          </div>
                        ) : (
                          <Feedback key={turn.id} turnId={turn.id} language={language} />
                        )
                      )}
                    </div>
                  );
                })}
                {goNotice && <p className="mira-sm" role="status">{goNotice}</p>}
                {(streaming || streamError) && pendingQuestion && (
                  <div className="mira-turn">
                    <div className="mira-qq">{pendingQuestion}</div>
                    {streaming && <StepsLine steps={steps} />}
                    {streamError && (
                      <>
                        <div className="mira-miss">{streamError.text}</div>
                        {streamError.retry && <div className="mira-lgb">
                          <button type="button" className="mira-pl mira-s" onClick={onRetry}>
                            {copy.tryAgain}
                          </button>
                        </div>}
                      </>
                    )}
                  </div>
                )}
                {activeJob && !turns.some(t => t.blocks.some(b => b.type === "action" && b.job.id === activeJob.id)) && (
                  <div className="mira-turn">
                    <JobCard
                      key={activeJob.id}
                      job={activeJob}
                      language={language}
                      readOnDevice={Boolean(readOnDeviceJobs?.[activeJob.id])}
                      onUpdate={onJobUpdate}
                      onDone={onJobDone}
                      onUndone={onJobUndone}
                      onAction={d => handleAction(d)}
                    />
                  </div>
                )}
                {pendingPictureAsk && (
                  <div className="mira-miss" role="alert">
                    <b>{copy.cannotReadOnDevice}</b>
                    <div className="mira-bt">
                      <button
                        type="button"
                        className="mira-go"
                        disabled={pendingPictureAsk.busy}
                        onClick={onConfirmSendPictures}
                      >
                        {copy.sendPictureToServer}
                      </button>
                      <button
                        type="button"
                        disabled={pendingPictureAsk.busy}
                        onClick={onCancelSendPictures}
                      >
                        {copy.cancel}
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
                <div ref={belowRef}>
                  {micDenied && (
                    <div className="mira-miss">
                      <p>{copy.micDeniedText}</p>
                    </div>
                  )}
                  {heardDraft && (
                    <div className="mira-turn">
                      <Heard
                        text={heardDraft.text}
                        chips={heardDraft.chips}
                        language={language}
                        pending
                        paused={draft.length > 0}
                        onCancel={() => setHeardDraft(null)}
                        onSubmit={finalText => {
                          const voiceChips = heardDraft.chips;
                          setHeardDraft(null);
                          onAsk(finalText, { source: "voice", chips: voiceChips });
                        }}
                      />
                    </div>
                  )}
                  {takingFiles && <StepsLine steps={[copy.readingFiles]} />}
                  {consentAsk && !consentNeeded && (
                    <ConsentAsk
                      key={consentAsk}
                      consentKey={consentAsk}
                      language={language}
                      onAgreed={next => onConsentAskDone?.(next)}
                      onDecline={() => onConsentAskDone?.(null)}
                    />
                  )}
                </div>
          </div>
            </>
          )}
          {!voiceChatOpen && !settingsOpen && !consentNeeded && onFiles && (
            <div className="mira-lgb">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*,application/pdf"
                multiple
                hidden
                aria-label={copy.addPicture}
                onChange={e => {
                  const chosen = Array.from(e.target.files ?? []);
                  e.target.value = "";
                  if (chosen.length > 0) onFiles(chosen);
                }}
              />
              <button
                type="button"
                className="mira-pl"
                disabled={takingFiles}
                onClick={() => fileInputRef.current?.click()}
              >
                {copy.addPicture}
              </button>
              {phone && (
                <button type="button" className="mira-pl" onClick={() => setSettingsOpen(true)}>{copy.consentNeededLink}</button>
              )}
            </div>
          )}
          {!settingsOpen && <Composer
            language={language}
            value={draft}
            placeholder={placeholder}
            quickMode={status?.mode === "quick"}
            streaming={streaming}
            inputRef={inputRef}
            onChange={setDraft}
            onSend={handleSend}
            onStop={onStop}
          />}
        </aside>
        {/* It lies over the send button, so it makes way for Stop while an answer is on its way. */}
        {micShown && draft.length === 0 && !settingsOpen && (isRecording || !streaming) && (
          <TalkButton
            language={language}
            disabled={!isRecording && (streaming || readingVoice)}
            onAskFirst={voiceOffered ? () => onConsentAsk?.("mira_voice") : undefined}
            cancelRef={talkCancelRef}
            onRecordingChange={handleRecordingChange}
            onRecorded={handleRecorded}
            onDenied={() => {
              setMicDenied(true);
              inputRef.current?.focus();
            }}
            onError={() => onShowToast?.(copy.voiceFailed)}
          />
        )}
        {receiptState && (
          <ReceiptSheet
            receipt={receiptState.data}
            loading={receiptState.loading}
            error={receiptState.error}
            language={language}
            savingPdf={receiptState.savingPdf}
            onSavePdf={handleSavePdf}
            onClose={() => setReceiptState(null)}
          />
        )}
      </div>
    </div>
  );

  return typeof document !== "undefined" ? createPortal(content, document.body) : content;
}
