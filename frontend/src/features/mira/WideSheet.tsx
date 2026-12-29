import * as Dialog from "@radix-ui/react-dialog";
import { type CSSProperties, Fragment, useState } from "react";
import { AnswerBlocks } from "./AnswerBlocks";
import { MIRA_COPY } from "./copy";
import { CloseIcon, MiraRingSvg } from "./Icons";
import type { Do, Lang, WideSheet } from "./types";

export interface WideSheetViewProps {
  sheet: WideSheet;
  language?: Lang;
  staticMode?: boolean;
  onDo?: (d: Do) => void;
  onField?: (key: string, value: string) => void;
  onSlider?: (key: string, value: string) => void;
  onClose: () => void;
}

export function WideSheetView({
  sheet,
  language = "en",
  staticMode = false,
  onDo,
  onField,
  onSlider,
  onClose,
}: WideSheetViewProps) {
  const copy = MIRA_COPY[language];
  const [sliderValues, setSliderValues] = useState<Record<string, string>>({});

  const body = (
    <>
      <div className="mira-wl">
        <AnswerBlocks blocks={sheet.left} bare staticMode={staticMode} onAction={onDo} />
      </div>
      <div className="mira-wr">
        <AnswerBlocks blocks={sheet.right} bare staticMode={staticMode} onAction={onDo} />
        {sheet.fields && sheet.fields.length > 0 && (
          <div className="mira-edt">
            {sheet.fields.map(f => (
              <div
                key={f.key}
                className={f.unsure ? "mira-w" : undefined}
                onClick={onField ? () => onField(f.key, f.value ?? "") : undefined}
              >
                <small>{f.label}</small>
                <b>{f.value ?? ""}</b>
              </div>
            ))}
          </div>
        )}
        {sheet.sliders &&
          sheet.sliders.map(s => {
            const val = sliderValues[s.key] ?? s.value;
            const minN = Number(s.min) || 0;
            const maxN = Number(s.max) || 100;
            const curN = Number(val) || minN;
            const pct = maxN > minN ? Math.round(((curN - minN) / (maxN - minN)) * 100) : 0;
            return (
              <Fragment key={s.key}>
                <div className="mira-amt">
                  <span>{s.label}</span>
                  <b>{s.shown}</b>
                </div>
                <input
                  type="range"
                  tabIndex={staticMode ? -1 : undefined}
                  min={s.min}
                  max={s.max}
                  step={s.step}
                  value={val}
                  aria-label={s.label}
                  style={{ "--mira-f": `${pct}%`, "--f": `${pct}%` } as CSSProperties}
                  onChange={e => {
                    const next = e.target.value;
                    setSliderValues(prev => ({ ...prev, [s.key]: next }));
                    onSlider?.(s.key, next);
                  }}
                />
              </Fragment>
            );
          })}
      </div>
    </>
  );

  if (staticMode) {
    return (
      <>
        <div className="mira-dim"></div>
        <section className="mira-ws mira-nw" aria-label={sheet.title}>
          <header>
            <MiraRingSvg />
            <div>
              <div className="mira-n">{sheet.title}</div>
              <div className="mira-d">{sheet.subtitle}</div>
            </div>
            <span className="mira-g"></span>
            <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true">
              <CloseIcon />
            </button>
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
            <Dialog.Content asChild>
              <section className="mira-ws mira-nw" aria-label={sheet.title}>
                <header>
                  <MiraRingSvg />
                  <div>
                    <Dialog.Title asChild>
                      <div className="mira-n">{sheet.title}</div>
                    </Dialog.Title>
                    <Dialog.Description asChild>
                      <div className="mira-d">{sheet.subtitle}</div>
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
