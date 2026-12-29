import { useEffect, useRef } from "react";
import { MIRA_COPY } from "./copy";
import { CloseIcon, MiraRingSvg } from "./Icons";
import type { Lang, Receipt } from "./types";

export interface ReceiptSheetProps {
  receipt: Receipt | null;
  loading?: boolean;
  error?: string | null;
  language?: Lang;
  savingPdf?: boolean;
  onSavePdf?: (id: string) => void;
  onClose: () => void;
}

export function ReceiptSheet({
  receipt,
  loading = false,
  error = null,
  language = "en",
  savingPdf = false,
  onSavePdf,
  onClose,
}: ReceiptSheetProps) {
  const copy = MIRA_COPY[language];
  const sheetRef = useRef<HTMLElement>(null);
  const closeBtnRef = useRef<HTMLButtonElement>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    previousFocusRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    closeBtnRef.current?.focus();
    return () => {
      previousFocusRef.current?.focus();
    };
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        onClose();
        return;
      }
      if (e.key === "Tab" && sheetRef.current) {
        const focusable = Array.from(
          sheetRef.current.querySelectorAll<HTMLElement>(
            'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
          ),
        );
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown, true);
    return () => window.removeEventListener("keydown", onKeyDown, true);
  }, [onClose]);

  return (
    <>
      <div className="mira-dim" onClick={onClose} />
      <section
        ref={sheetRef}
        className="mira-ws mira-nw"
        role="dialog"
        aria-modal="true"
        aria-label={copy.receiptTitle}
      >
        <header>
          <MiraRingSvg />
          <div>
            <div className="mira-n">{copy.receiptTitle}</div>
            {receipt && <div className="mira-d">{receipt.title}</div>}
          </div>
          <span className="mira-g"></span>
          <button
            ref={closeBtnRef}
            className="mira-ib"
            type="button"
            aria-label={copy.receiptClose}
            onClick={onClose}
          >
            <CloseIcon />
          </button>
        </header>
        <div className="mira-wl">
          {loading && <p className="mira-sm">{copy.loading}</p>}
          {error && <div className="mira-miss">{error}</div>}
          {receipt && (
            <>
              {receipt.formula && (
                <div className="mira-wa">
                  <p>{receipt.formula}</p>
                </div>
              )}
              {receipt.data_dates.length > 0 && (
                <div style={{ marginTop: "14px" }}>
                  {receipt.data_dates.map((d, i) => (
                    <div key={i} className="mira-ln">
                      <span>{d.label}</span>
                      <span>{d.value}</span>
                    </div>
                  ))}
                </div>
              )}
              <p className="mira-sm">{receipt.rule_version}</p>
            </>
          )}
        </div>
        <div className="mira-wr">
          {receipt && (
            <>
              {receipt.newer_data && (
                <div className="mira-miss">
                  <b>{copy.receiptNewerData}</b>
                </div>
              )}
              {receipt.inputs.map((r, i) => (
                <div key={`in-${i}`} className="mira-ln">
                  <span>{r.label}</span>
                  <span>{r.value}</span>
                </div>
              ))}
              {receipt.figures.map((r, i) => (
                <div key={`fig-${i}`} className={r.total ? "mira-ln mira-t" : "mira-ln"}>
                  <span>{r.label}</span>
                  <span>{r.value}</span>
                </div>
              ))}
              {receipt.left_out.length > 0 && (
                <div className="mira-miss" style={{ marginTop: "12px" }}>
                  <b>{copy.receiptNotIncluded}:</b> {receipt.left_out.join(" ")}
                </div>
              )}
              <div className="mira-foot">
                <button
                  className="mira-pl"
                  type="button"
                  disabled={savingPdf}
                  onClick={() => onSavePdf?.(receipt.id)}
                >
                  {copy.receiptSavePdf}
                </button>
              </div>
            </>
          )}
        </div>
      </section>
    </>
  );
}
