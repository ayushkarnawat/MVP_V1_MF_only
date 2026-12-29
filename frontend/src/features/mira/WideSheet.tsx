import * as Dialog from "@radix-ui/react-dialog";
import { type ReactNode, useState } from "react";
import { AnswerBlocks } from "./AnswerBlocks";
import type { Again } from "./blocks/Chart";
import { MIRA_COPY } from "./copy";
import { CloseIcon, MiraRingSvg } from "./Icons";
import { SliderRows } from "./SliderRows";
import type { Do, Lang, WideSheet } from "./types";
import { useSliders } from "./useSliders";

export interface WideSheetViewProps {
  sheet: WideSheet;
  language?: Lang;
  staticMode?: boolean;
  /** A request is running: sliders, tabs and buttons wait. */
  busy?: boolean;
  /** A sentence that is ready to show. The sheet stays as it was. */
  error?: string | null;
  onDo?: (d: Do) => void;
  /** For sheets that bring their own markup for fields. Here a field is only label and value. */
  onField?: (key: string, value: string) => void;
  /** All values, 300 ms after the last move. */
  onSlider?: (values: Record<string, string>) => void;
  /** A tab or slider of a chart inside the sheet. */
  onAgain?: (again: Again) => void;
  onClose: () => void;
  /** Below the right side, for example a text to copy. */
  children?: ReactNode;
}

export function WideSheetView({
  sheet,
  language = "en",
  staticMode = false,
  busy = false,
  error = null,
  onDo,
  onSlider,
  onAgain,
  onClose,
  children,
}: WideSheetViewProps) {
  const copy = MIRA_COPY[language];
  const { valueOf, move } = useSliders(sheet.sliders, onSlider);
  // Radix gives focus back to its own trigger button. There is none here, so remember who had it.
  const [cameFrom] = useState(() => (typeof document === "undefined" ? null : document.activeElement as HTMLElement | null));
  const handleDo = (d: Do) => { if (!busy) onDo?.(d); };

  const body = (
    <>
      <div className="mira-wl">
        <AnswerBlocks blocks={sheet.left} bare staticMode={staticMode} busy={busy} onAction={handleDo} onAgain={onAgain} />
      </div>
      <div className="mira-wr">
        {error && <div className="mira-miss" role="alert">{error}</div>}
        <AnswerBlocks blocks={sheet.right} bare staticMode={staticMode} busy={busy} onAction={handleDo} onAgain={onAgain} />
        {sheet.fields && sheet.fields.length > 0 && (
          <div className="mira-edt">
            {sheet.fields.map(f => (
              <div key={f.key} className={f.unsure ? "mira-w" : undefined}>
                <small>{f.label}</small>
                <b>{f.value ?? ""}</b>
              </div>
            ))}
          </div>
        )}
        {sheet.sliders && <SliderRows sliders={sheet.sliders} valueOf={valueOf} onMove={move} staticMode={staticMode} busy={busy} />}
        {children}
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
            <Dialog.Content
              asChild
              onCloseAutoFocus={e => {
                e.preventDefault();
                if (cameFrom?.isConnected) cameFrom.focus();
              }}
            >
              <section className="mira-ws mira-nw" aria-label={sheet.title} aria-busy={busy}>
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
