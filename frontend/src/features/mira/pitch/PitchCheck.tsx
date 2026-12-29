import * as Dialog from "@radix-ui/react-dialog";
import { type CSSProperties, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "../copy";
import { DraftCard } from "../DraftCard";
import { CloseIcon, MiraRingSvg } from "../Icons";
import { checkPitch, getSheet, savePromise, updatePitch } from "../miraApi";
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

function extractBlocks(sheet: WideSheet) {
  const leftTextBlock = sheet.left.find(b => b.type === "sentence") as Extract<Block, { type: "sentence" }> | undefined;
  const rightBlocks = sheet.right;
  const leadBlock = rightBlocks.find(b => b.type === "sentence") as Extract<Block, { type: "sentence" }> | undefined;
  const figBlock = rightBlocks.find(b => b.type === "figure") as Extract<Block, { type: "figure" }> | undefined;
  const barsBlock = rightBlocks.find(b => b.type === "rows" && b.style === "bars") as Extract<Block, { type: "rows" }> | undefined;
  const checksBlock = rightBlocks.find(b => b.type === "rows" && b.style === "checks") as Extract<Block, { type: "rows" }> | undefined;
  const nextBlock = rightBlocks.find(b => b.type === "next") as Extract<Block, { type: "next" }> | undefined;
  return {
    pitchText: leftTextBlock?.text ?? "",
    leadText: leadBlock?.text ?? "",
    figureText: figBlock?.value ?? "",
    bars: barsBlock?.rows ?? [],
    checks: checksBlock?.rows ?? [],
    actions: nextBlock?.items ?? [],
  };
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
}: PitchCheckProps) {
  const copy = MIRA_COPY[language];
  const [sheet, setSheet] = useState<WideSheet | null>(initialSheet ?? null);
  const [pitchText, setPitchText] = useState(() => staticData?.text ?? (initialSheet ? extractBlocks(initialSheet).pitchText : ""));
  const [busy, setBusy] = useState(!staticMode && !initialSheet && !staticData);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [draft, setDraft] = useState<{ title: string; text: string } | null>(null);
  const [cameFrom] = useState(() => (typeof document === "undefined" ? null : (document.activeElement as HTMLElement | null)));
  const abortRef = useRef<AbortController | null>(null);
  const sheetRef = useRef(sheet);
  sheetRef.current = sheet;

  useEffect(() => {
    if (staticMode || initialSheet || staticData) return;
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy(true);
    setError(null);
    getSheet("pitch", { id, member_id: memberId ?? undefined }, controller.signal)
      .then(found => {
        if (controller.signal.aborted) return;
        setSheet(found);
        setPitchText(extractBlocks(found).pitchText);
        setBusy(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? copy.receiptFailed);
        setBusy(false);
      });
    return () => controller.abort();
  }, [id, memberId, staticMode, initialSheet, staticData, copy.receiptFailed]);

  const handleSliderSend = (values: Record<string, string>) => {
    const currentId = sheetRef.current?.id ?? id;
    if (!currentId || staticMode) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy(true);
    setError(null);
    updatePitch(currentId, { sliders: values }, controller.signal)
      .then(updated => {
        if (controller.signal.aborted) return;
        setSheet(updated);
        setBusy(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? copy.streamFailedText);
        setBusy(false);
      });
  };

  const activeSliders = staticData?.sliders ?? sheet?.sliders;
  const { valueOf, move } = useSliders(activeSliders, handleSliderSend);

  const handleCheck = () => {
    if (busy || staticMode || !pitchText.trim()) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy(true);
    setError(null);
    checkPitch({ text: pitchText, source: "paste" }, controller.signal)
      .then(updated => {
        if (controller.signal.aborted) return;
        setSheet(updated);
        setBusy(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? copy.streamFailedText);
        setBusy(false);
      });
  };

  const handleSavePromise = () => {
    if (busy || staticMode) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy(true);
    setError(null);
    savePromise({ pitch_id: sheet?.id, promised: pitchText }, controller.signal)
      .then(() => {
        if (controller.signal.aborted) return;
        setToast(copy.pitchSavedToast);
        setBusy(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? copy.streamFailedText);
        setBusy(false);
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

  const extracted = sheet ? extractBlocks(sheet) : null;
  const isLiveStatic = staticData?.variant === "live";

  const renderLiveBody = () => {
    const lead = staticData?.lead ?? extracted?.leadText ?? "";
    const figure = staticData?.figure ?? extracted?.figureText ?? "";
    const bars = staticData?.bars ?? extracted?.bars.map((b, idx) => ({
      label: b.label,
      value: b.value ?? "",
      width: `${b.bar ?? 0}%`,
      background: idx === 0 ? "var(--mira-muted)" : idx === 1 ? "#22C55E" : "#2563EB",
    })) ?? [];
    const checks = staticData?.checks ?? extracted?.checks ?? [];
    const actions = extracted?.actions ?? [];

    return (
      <>
        <div className="mira-wl">
          <h5>{copy.pitchToldHeading}</h5>
          <textarea
            id="mira-ptxt"
            className="mira-wa"
            aria-label={copy.pitchTextareaAria}
            value={pitchText}
            readOnly={staticMode}
            onChange={e => setPitchText(e.target.value)}
          />
          <div className="mira-bt">
            <button
              type="button"
              className="mira-go"
              id="mira-pc"
              disabled={busy}
              onClick={handleCheck}
            >
              {copy.pitchCheckButton}
            </button>
          </div>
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
                      disabled={busy}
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
          <div className="mira-res" id="mira-pres" aria-live="polite">
            {lead && <p>{lead}</p>}
            {figure && <div className="mira-big">{figure}</div>}
            {bars.length > 0 && (
              <div className="mira-hb">
                {bars.map((bar, i) => (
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
          <Claims id="mira-pcl" rows={checks} />
          {!staticMode && actions.length > 0 && (
            <div className="mira-foot">
              {actions.map((act, i) => (
                <button
                  key={i}
                  type="button"
                  className={act.primary ? "mira-pl mira-s" : "mira-pl"}
                  disabled={busy}
                  onClick={() => {
                    if (act.do.kind === "draft") {
                      setDraft(act.do);
                    } else if (act.do.kind === "sheet" && act.do.sheet === "promises") {
                      handleSavePromise();
                    } else {
                      onDo?.(act.do);
                    }
                  }}
                >
                  {act.label}
                </button>
              ))}
            </div>
          )}
          {toast && <div className="mira-sm" role="status">{toast}</div>}
          {draft && <DraftCard title={draft.title} text={draft.text} language={language} onClose={() => setDraft(null)} />}
        </div>
      </>
    );
  };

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
        <div className="mira-shot mira-app">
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
