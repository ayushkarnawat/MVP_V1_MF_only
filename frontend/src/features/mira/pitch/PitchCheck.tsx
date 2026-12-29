import * as Dialog from "@radix-ui/react-dialog";
import { type CSSProperties, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { AnswerBlocks } from "../AnswerBlocks";
import { MIRA_COPY } from "../copy";
import { DraftCard } from "../DraftCard";
import { CloseIcon, MiraRingSvg } from "../Icons";
import { checkPitch, getSheet, updatePitch } from "../miraApi";
import { savePromiseOnce } from "../promises/savePromiseOnce";
import type { Block, Do, Lang, Row, Slider, WideSheet } from "../types";
import { useSliders } from "../useSliders";
import { Claims } from "./Claims";
import { type PitchClaim, WhatYouWereTold } from "./WhatYouWereTold";

export interface PitchStaticData {
  variant: "n1" | "live";
  text: string;
  claims?: PitchClaim[];
  attribution?: string;
  rateHeading?: string;
  rateNote?: string;
  rateSliderValue?: string;
  bars: { label: string; value: string; width: string; background: string }[];
  lead: string;
  figure: string;
  checks: Row[];
  sliders?: (Slider & { id?: string; valueId?: string })[];
  footButtons?: { label: string; primary?: boolean }[];
}

export interface PitchCheckProps {
  id?: string;
  memberId?: string | null;
  language?: Lang;
  initialSheet?: WideSheet;
  staticData?: PitchStaticData;
  staticMode?: boolean;
  onDo?: (d: Do) => void;
  onClose: () => void;
  onPromiseSaved?: () => void;
}

const SLIDER_HTML_IDS: Record<string, { input: string; label: string }> = {
  pay: { input: "mira-pp", label: "mira-ppv" },
  years: { input: "mira-py", label: "mira-pyv" },
  get: { input: "mira-pg", label: "mira-pgv" },
  end: { input: "mira-pend", label: "mira-ptv" },
  rate: { input: "mira-pr", label: "mira-prv" },
};

function sliderPct(s: Slider, raw: string): number {
  const min = Number(s.min) || 0;
  const max = Number(s.max) || 100;
  const at = Number.isFinite(Number(raw)) ? Number(raw) : min;
  return max > min ? ((at - min) / (max - min)) * 100 : 0;
}

/** The first sentence on the left is the checked text, letter for letter. What follows is a note about it. */
function extractLeftText(sheet: WideSheet): string {
  const first = sheet.left.find(b => b.type === "sentence");
  return first?.type === "sentence" ? first.text : "";
}

export function PitchCheck({
  id,
  memberId = null,
  language = "en",
  initialSheet,
  staticData,
  staticMode = false,
  onDo,
  onClose,
  onPromiseSaved,
}: PitchCheckProps) {
  const copy = MIRA_COPY[language];
  const [sheet, setSheet] = useState<WideSheet | null>(initialSheet ?? null);
  const [pitchText, setPitchText] = useState(() => staticData?.text ?? (initialSheet ? extractLeftText(initialSheet) : ""));
  const [checking, setChecking] = useState(!staticMode && !initialSheet && !staticData);
  const [sliding, setSliding] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedId, setSavedId] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [draft, setDraft] = useState<{ title: string; text: string } | null>(null);
  const [cameFrom] = useState(() => (typeof document === "undefined" ? null : (document.activeElement as HTMLElement | null)));
  const checkAbortRef = useRef<AbortController | null>(null);
  const sliderAbortRef = useRef<AbortController | null>(null);
  const userEditedRef = useRef(false);
  const pendingSliderRef = useRef<Record<string, string> | null>(null);
  const checkingRef = useRef(checking);
  checkingRef.current = checking;
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const sheetRef = useRef(sheet);
  sheetRef.current = sheet;
  const failedTextRef = useRef(copy.receiptFailed);
  failedTextRef.current = copy.receiptFailed;
  const streamFailedRef = useRef(copy.streamFailedText);
  streamFailedRef.current = copy.streamFailedText;

  useEffect(() => () => {
    checkAbortRef.current?.abort();
    sliderAbortRef.current?.abort();
  }, []);

  useEffect(() => {
    if (editing) textareaRef.current?.focus();
  }, [editing]);

  /** Only what the person moved is kept while another check runs; the rest comes from the new pitch. */
  const movedOnly = (values: Record<string, string>) =>
    Object.fromEntries(Object.entries(values).filter(([key, value]) => sheetRef.current?.sliders?.find(s => s.key === key)?.value !== value));
  const over = (found: WideSheet, moved: Record<string, string>) =>
    Object.fromEntries((found.sliders ?? []).map(s => [s.key, moved[s.key] ?? s.value]));

  const sendSliderUpdate = (targetId: string, values: Record<string, string>) => {
    if (staticMode) return;
    sliderAbortRef.current?.abort();
    const controller = new AbortController();
    sliderAbortRef.current = controller;
    setSliding(true);
    setError(null);
    updatePitch(targetId, { sliders: values }, controller.signal)
      .then(updated => {
        if (controller.signal.aborted) return;
        setSheet(updated);
        setSliding(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? streamFailedRef.current);
        setSliding(false);
      });
  };

  useEffect(() => {
    if (staticMode || initialSheet || staticData) return;
    userEditedRef.current = false;
    setEditing(false);
    checkAbortRef.current?.abort();
    const controller = new AbortController();
    checkAbortRef.current = controller;
    setChecking(true);
    checkingRef.current = true;
    setError(null);
    getSheet("pitch", { id, member_id: memberId ?? undefined }, controller.signal)
      .then(found => {
        if (controller.signal.aborted) return;
        setSheet(found);
        if (!userEditedRef.current) {
          setPitchText(extractLeftText(found));
        }
        setChecking(false);
        checkingRef.current = false;
        const pending = pendingSliderRef.current;
        if (pending) {
          pendingSliderRef.current = null;
          sendSliderUpdate(found.id, over(found, pending));
        }
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        pendingSliderRef.current = null;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? failedTextRef.current);
        setChecking(false);
        checkingRef.current = false;
      });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, memberId, staticMode, initialSheet, staticData]);

  const handleSliderSend = (values: Record<string, string>) => {
    if (staticMode) return;
    if (checkingRef.current) {
      pendingSliderRef.current = { ...pendingSliderRef.current, ...movedOnly(values) };
      return;
    }
    const currentId = sheetRef.current?.id ?? id;
    if (!currentId) return;
    sendSliderUpdate(currentId, values);
  };

  const activeSliders = staticData?.sliders ?? sheet?.sliders;
  const { valueOf, move } = useSliders(activeSliders, handleSliderSend);

  const handleCheck = () => {
    if (checking || staticMode || !pitchText.trim()) return;
    userEditedRef.current = false;
    sliderAbortRef.current?.abort();   // a late reply for the old pitch must not come back over the new one
    setSliding(false);
    checkAbortRef.current?.abort();
    const controller = new AbortController();
    checkAbortRef.current = controller;
    setChecking(true);
    checkingRef.current = true;
    setError(null);
    checkPitch({ text: pitchText, source: "paste" }, controller.signal)
      .then(updated => {
        if (controller.signal.aborted) return;
        setSheet(updated);
        setToast(null);
        setEditing(false);
        setChecking(false);
        checkingRef.current = false;
        const pending = pendingSliderRef.current;
        if (pending) {
          pendingSliderRef.current = null;
          sendSliderUpdate(updated.id, over(updated, pending));
        }
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        pendingSliderRef.current = null;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? streamFailedRef.current);
        setChecking(false);
        checkingRef.current = false;
      });
  };

  const leftSentenceIdx = sheet ? sheet.left.findIndex(b => b.type === "sentence") : -1;
  const checkedText = leftSentenceIdx >= 0 && sheet?.left[leftSentenceIdx]?.type === "sentence"
    ? sheet.left[leftSentenceIdx].text
    : "";
  const leftRest = sheet ? sheet.left.filter((_, i) => i !== leftSentenceIdx) : [];

  const saved = savedId !== null && savedId === sheet?.id;
  const handleSavePromise = (explicitId?: string) => {
    const pitchId = explicitId ?? sheet?.id;
    if (saving || saved || staticMode || !pitchId) return;
    setSaving(true);
    setError(null);
    savePromiseOnce(pitchId, checkedText)
      .then(() => {
        setSaving(false);
        setSavedId(pitchId);
        setToast(copy.pitchSavedToast);
        onPromiseSaved?.();
      })
      .catch(err => {
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? streamFailedRef.current);
        setSaving(false);
      });
  };

  const renderN1Static = (d: PitchStaticData) => (
    <>
      <div className="mira-wl">
        <h5>{copy.pitchToldHeading}</h5>
        <WhatYouWereTold text={d.text} claims={d.claims ?? []} attribution={d.attribution} />
        {d.rateHeading && <h5 style={{ marginTop: 20 }}>{d.rateHeading}</h5>}
        <div className="mira-hb">
          {d.bars.map((bar, i) => (
            <div key={i}>
              <span>{bar.label}</span>
              <i>
                <u style={{ width: bar.width, background: bar.background }} />
              </i>
              <b>{bar.value}</b>
            </div>
          ))}
        </div>
        {d.rateNote && <p className="mira-sm">{d.rateNote}</p>}
        <input
          type="range"
          tabIndex={-1}
          aria-label="Yearly rate"
          defaultValue={d.rateSliderValue ?? "50"}
          style={{ "--f": `${d.rateSliderValue ?? "50"}%` } as CSSProperties}
        />
      </div>
      <div className="mira-wr">
        <p className="mira-sm" style={{ margin: 0 }}>{d.lead}</p>
        <div className="mira-num">{d.figure}</div>
        <Claims rows={d.checks} />
        {d.footButtons && d.footButtons.length > 0 && (
          <div className="mira-foot">
            {d.footButtons.map((btn, i) => (
              <button key={i} className={btn.primary ? "mira-pl mira-s" : "mira-pl"} type="button" tabIndex={-1}>
                {btn.label}
              </button>
            ))}
          </div>
        )}
      </div>
    </>
  );

  const isLiveStatic = staticData?.variant === "live";
  const busy = checking || sliding || saving;

  const handleSheetAction = (d: Do) => {
    if (d.kind === "draft") {
      setDraft(d);
    } else if (d.kind === "sheet" && d.sheet === "promises") {
      handleSavePromise(d.id);
    } else {
      onDo?.(d);
    }
  };

  const rightBlocks: Block[] = (sheet?.right ?? []).map(b =>
    b.type === "next" && (saving || saved)
      ? {
          ...b,
          items: b.items.map(item =>
            item.do.kind === "sheet" && item.do.sheet === "promises"
              ? { ...item, label: copy.pitchSavedToast }
              : item,
          ),
        }
      : b,
  );

  const showMarks = !staticData && !editing && Boolean(sheet?.marks && sheet.marks.length > 0) && pitchText === checkedText;

  const renderLiveBody = () => (
    <>
      <div className="mira-wl">
        <h5>{copy.pitchToldHeading}</h5>
        {showMarks ? (
          <WhatYouWereTold
            text={checkedText}
            claims={sheet?.marks ?? []}
            onEdit={() => setEditing(true)}
          />
        ) : (
          <textarea
            ref={textareaRef}
            id="mira-ptxt"
            className="mira-wa"
            aria-label={copy.pitchTextareaAria}
            value={pitchText}
            readOnly={staticMode}
            onChange={e => {
              userEditedRef.current = true;
              setPitchText(e.target.value);
            }}
            onBlur={() => {
              if (sheet?.marks && sheet.marks.length > 0 && pitchText === checkedText) {
                setEditing(false);
              }
            }}
          />
        )}
        <div className="mira-bt">
          <button
            type="button"
            className="mira-go"
            id="mira-pc"
            disabled={checking}
            onClick={handleCheck}
          >
            {copy.pitchCheckButton}
          </button>
        </div>
        {!staticData && leftRest.length > 0 && (
          <AnswerBlocks blocks={leftRest} bare busy={checking || sliding} onAction={handleSheetAction} />
        )}
        {activeSliders && activeSliders.length > 0 && (
          <div className="mira-grid2">
            {activeSliders.map(s => {
              const raw = valueOf(s);
              const pct = sliderPct(s, raw);
              const ids = SLIDER_HTML_IDS[s.key];
              const inputId = (s as { id?: string }).id ?? ids?.input;
              const valueId = (s as { valueId?: string }).valueId ?? ids?.label;
              return (
                <label key={s.key}>
                  {`${s.label} `}
                  <b id={valueId}>{s.shown}</b>
                  <input
                    type="range"
                    id={inputId}
                    min={s.min}
                    max={s.max}
                    step={s.step}
                    value={raw}
                    style={{ "--f": `${pct}%` } as CSSProperties}
                    onChange={e => move(s.key, e.target.value)}
                  />
                </label>
              );
            })}
          </div>
        )}
      </div>
      <div className="mira-wr">
        {error && <div className="mira-miss" role="alert">{error}</div>}
        {staticData ? (
          <>
            <div className="mira-res" id="mira-pres" aria-live="polite">
              {staticData.lead && <p>{staticData.lead}</p>}
              {staticData.figure && <div className="mira-big">{staticData.figure}</div>}
              {staticData.bars.length > 0 && (
                <div className="mira-hb">
                  {staticData.bars.map((bar, i) => (
                    <div key={i}>
                      <span>{bar.label}</span>
                      <i>
                        <u style={{ width: bar.width, background: bar.background }} />
                      </i>
                      <b>{bar.value}</b>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <Claims id="mira-pcl" rows={staticData.checks} />
          </>
        ) : (
          <AnswerBlocks
            blocks={rightBlocks}
            bare
            language={language}
            busy={checking || sliding}
            onAction={handleSheetAction}
            isActionDisabled={d => d.kind === "sheet" && d.sheet === "promises" && (saving || saved || !sheet?.id)}
          />
        )}
        {toast && <div className="mira-sm" role="status">{toast}</div>}
        {draft && <DraftCard title={draft.title} text={draft.text} language={language} onClose={() => setDraft(null)} />}
      </div>
    </>
  );

  const title = sheet?.title ?? copy.pitchTitle;
  const subtitle = sheet?.subtitle ?? copy.pitchSubtitle;
  const body = staticData?.variant === "n1" ? renderN1Static(staticData) : renderLiveBody();

  if (staticMode) {
    return (
      <>
        <div className="mira-dim"></div>
        <section className="mira-ws mira-nw" aria-label={title}>
          <header>
            <MiraRingSvg />
            <div>
              <div className="mira-n">{title}</div>
              <div className="mira-d">{subtitle}</div>
            </div>
            <span className="mira-g"></span>
            {isLiveStatic ? (
              <button className="mira-ib" type="button" data-shut="" aria-label={copy.receiptClose}>
                <CloseIcon />
              </button>
            ) : (
              <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true">
                <CloseIcon />
              </button>
            )}
          </header>
          {body}
        </section>
      </>
    );
  }

  return (
    <Dialog.Root
      open
      onOpenChange={open => {
        if (!open) onClose();
      }}
    >
      <Dialog.Portal>
        <div className="mira-shot mira-live mira-app">
          <div className="mira-stage">
            <Dialog.Overlay asChild>
              <div className="mira-dim" />
            </Dialog.Overlay>
            <Dialog.Content
              asChild
              onCloseAutoFocus={e => {
                e.preventDefault();
                if (cameFrom?.isConnected) cameFrom.focus();
              }}
            >
              <section className="mira-ws mira-nw" aria-label={title} aria-busy={busy}>
                <header>
                  <MiraRingSvg />
                  <div>
                    <Dialog.Title asChild>
                      <div className="mira-n">{title}</div>
                    </Dialog.Title>
                    <Dialog.Description asChild>
                      <div className="mira-d">{subtitle}</div>
                    </Dialog.Description>
                  </div>
                  <span className="mira-g"></span>
                  <Dialog.Close asChild>
                    <button className="mira-ib" type="button" aria-label={copy.receiptClose}>
                      <CloseIcon />
                    </button>
                  </Dialog.Close>
                </header>
                {body}
              </section>
            </Dialog.Content>
          </div>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
