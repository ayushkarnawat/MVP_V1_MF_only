import { Fragment } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg } from "../Icons";
import type { Do, Lang, WideSheet } from "../types";

export interface CompareAppsProps {
  sheet: WideSheet;
  language?: Lang;
  staticMode?: boolean;
  onDo?: (d: Do) => void;
  onClose: () => void;
}

export function CompareApps({
  sheet,
  language = "en",
  staticMode = false,
  onDo,
  onClose,
}: CompareAppsProps) {
  const copy = MIRA_COPY[language];

  const leftRows = sheet.left.find(b => b.type === "rows");
  const leftNote = sheet.left.find(b => b.type === "sentence");
  const rightFigure = sheet.right.find(b => b.type === "figure");
  const rightRows = sheet.right.find(b => b.type === "rows");
  const rightMissing = sheet.right.find(b => b.type === "missing");
  const rightNext = sheet.right.find(b => b.type === "next");

  const inner = (
    <section className="mira-ws mira-nw" aria-label={sheet.title}>
      <header>
        <MiraRingSvg />
        <div>
          <div className="mira-n">{sheet.title}</div>
          <div className="mira-d">{sheet.subtitle}</div>
        </div>
        <span className="mira-g"></span>
        {staticMode ? (
          <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true">
            <CloseIcon />
          </button>
        ) : (
          <Dialog.Close asChild>
            <button className="mira-ib" type="button" aria-label={copy.receiptClose} onClick={onClose}>
              <CloseIcon />
            </button>
          </Dialog.Close>
        )}
      </header>
      <div className="mira-wl">
        {leftRows && leftRows.type === "rows" &&
          leftRows.rows.map((r, i) => (
            <Fragment key={i}>
              <h5 style={i > 0 ? { marginTop: 22 } : undefined}>{r.label}</h5>
              <div className="mira-wa">
                <b style={{ font: "600 32px var(--mira-h)" }}>{r.value}</b>
                {r.sub && <p style={{ margin: "4px 0 0" }}>{r.sub}</p>}
              </div>
            </Fragment>
          ))}
        {leftNote && leftNote.type === "sentence" && (
          <p className="mira-sm" style={{ marginTop: 18 }}>
            {leftNote.text}
          </p>
        )}
      </div>
      <div className="mira-wr">
        {rightFigure && rightFigure.type === "figure" && (
          <>
            {rightFigure.caption && (
              <p className="mira-sm" style={{ margin: 0 }}>
                {rightFigure.caption}
              </p>
            )}
            <div className="mira-num">{rightFigure.value}</div>
          </>
        )}
        {rightRows && rightRows.type === "rows" &&
          rightRows.rows.map((r, i) => (
            <div key={i} className="mira-cl">
              <span
                className={
                  r.mark === "ok"
                    ? "mira-ck mira-ok"
                    : r.mark === "q"
                      ? "mira-ck mira-q"
                      : "mira-ck mira-nn"
                }
              >
                {r.mark_text ?? (r.mark === "ok" ? "✓" : "–")}
              </span>
              <div>
                <b>{r.label}</b>
                {r.sub && <p>{r.sub}</p>}
              </div>
            </div>
          ))}
        {rightMissing && rightMissing.type === "missing" && (
          <div
            className="mira-miss"
            style={{ background: "var(--mira-tint)", color: "var(--mira-tx)" }}
          >
            <b style={{ color: "var(--mira-tx)" }}>{rightMissing.title}</b>
            {rightMissing.text}
          </div>
        )}
        {rightNext && rightNext.type === "next" && (
          <div className="mira-foot">
            {rightNext.items.map((item, i) => (
              <button
                key={i}
                className={item.primary ? "mira-pl mira-s" : "mira-pl"}
                type="button"
                tabIndex={staticMode ? -1 : undefined}
                onClick={() => onDo?.(item.do)}
              >
                {item.label}
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );

  if (staticMode) return inner;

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
            <Dialog.Content asChild>{inner}</Dialog.Content>
          </div>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
