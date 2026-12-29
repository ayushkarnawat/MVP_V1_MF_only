import { useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { ApiError } from "../../../lib/apiClient";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg } from "../Icons";
import { orderCheck } from "../miraApi";
import type { Do, Field, Lang, WideSheet } from "../types";

export interface OrderCheckProps {
  sheet: WideSheet;
  language?: Lang;
  staticMode?: boolean;
  liveVariant?: boolean;
  onDo?: (d: Do) => void;
  onClose: () => void;
}

export function OrderCheck({
  sheet: initialSheet,
  language = "en",
  staticMode = false,
  liveVariant = false,
  onDo,
  onClose,
}: OrderCheckProps) {
  const copy = MIRA_COPY[language];
  const [sheet, setSheet] = useState<WideSheet>(initialSheet);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const fields: Field[] = sheet.fields ?? [];
  const orderHeading = fields.find(f => f.key === "action")?.value ?? copy.orderCheckDefaultHeading;
  const ctaField = fields.find(f => f.key === "cta");
  const displayFields = fields.filter(f => f.key !== "action" && f.key !== "cta");
  const isPayment = fields.some(f => f.key === "card" || f.key === "otp");

  const leftSent = sheet.left.find(b => b.type === "sentence");
  const rightFigure = sheet.right.find(b => b.type === "figure");
  const rightRows = sheet.right.find(b => b.type === "rows");
  const rightNext = sheet.right.find(b => b.type === "next");
  const rightSentences = sheet.right.filter(b => b.type === "sentence");

  const handleFieldSave = async (key: string, value: string) => {
    setEditingKey(null);
    const prevFields = sheet.fields;
    const nextFields: Record<string, string> = {};
    for (const f of fields) {
      nextFields[f.key] = f.key === key ? value : (f.value ?? "");
    }
    setSheet(prev => ({
      ...prev,
      fields: (prev.fields ?? []).map(f => (f.key === key ? { ...f, value } : f)),
    }));
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy(true);
    setError(null);
    try {
      const updated = await orderCheck({ fields: nextFields }, controller.signal);
      if (!controller.signal.aborted) {
        setSheet(updated);
      }
    } catch (err) {
      if (controller.signal.aborted) return;
      setSheet(prev => ({ ...prev, fields: prevFields }));
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      if (!controller.signal.aborted) {
        setBusy(false);
      }
    }
  };

  const renderTicket = () => (
    <div className="mira-frm mira-tk">
      <h6>{orderHeading}</h6>
      {displayFields.map(f => {
        const isEditing = !staticMode && !isPayment && editingKey === f.key;
        return (
          <div key={f.key}>
            <small>{f.label}</small>
            {isEditing ? (
              <form
                onSubmit={e => {
                  e.preventDefault();
                  void handleFieldSave(f.key, draft);
                }}
              >
                <input
                  aria-label={f.label}
                  value={draft}
                  autoFocus
                  onChange={e => setDraft(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === "Escape") {
                      e.stopPropagation();
                      setEditingKey(null);
                    }
                  }}
                />
                <button type="submit" className="mira-pl">
                  {copy.editFieldSave}
                </button>
              </form>
            ) : staticMode || isPayment ? (
              <i>{f.value ?? ""}</i>
            ) : (
              <i>
                <button
                  type="button"
                  onClick={() => {
                    setEditingKey(f.key);
                    setDraft(f.value ?? "");
                  }}
                >
                  {f.value ?? ""}
                </button>
              </i>
            )}
          </div>
        );
      })}
      {ctaField?.value && (
        <span className={liveVariant ? "mira-tkb" : "mira-tb"}>{ctaField.value}</span>
      )}
    </div>
  );

  const inner = (
    <section className="mira-ws mira-nw" aria-label={sheet.title} aria-busy={busy}>
      <header>
        <MiraRingSvg />
        <div>
          <div className="mira-n">{sheet.title}</div>
          <div className="mira-d">{sheet.subtitle}</div>
        </div>
        <span className="mira-g"></span>
        {staticMode ? (
          <button
            className="mira-ib"
            type="button"
            {...(liveVariant ? { "data-shut": "", "aria-label": copy.receiptClose } : { tabIndex: -1, "aria-hidden": true })}
          >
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
        <h5>{copy.orderCheckAboutToDo}</h5>
        {liveVariant ? <div id="mira-otk">{renderTicket()}</div> : renderTicket()}
        {leftSent && leftSent.type === "sentence" && (
          <p className="mira-sm" style={{ marginTop: 18 }}>
            {leftSent.text}
          </p>
        )}
      </div>
      <div className="mira-wr">
        {error && (
          <div className="mira-miss" role="alert">
            {error}
          </div>
        )}
        {liveVariant ? (
          <div className="mira-res" id="mira-ors" aria-live="polite">
            {rightFigure && rightFigure.type === "figure" && (
              <div className="mira-big mira-sm2">{rightFigure.value}</div>
            )}
            {rightRows && rightRows.type === "rows" && (
              <ul className="mira-pts">
                {rightRows.rows.map((r, i) => (
                  <li key={i}>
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
                    <span>{r.label}</span>
                  </li>
                ))}
              </ul>
            )}
            {rightSentences[0] && rightSentences[0].type === "sentence" && (
              <p className="mira-fine">{rightSentences[0].text}</p>
            )}
          </div>
        ) : (
          <>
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
            {rightRows && rightRows.type === "rows" && (
              <>
                {rightRows.rows.map((r, i) => (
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
              </>
            )}
            {rightNext && rightNext.type === "next" && (
              <div className="mira-foot">
                {rightNext.check && <span className="mira-chk">{rightNext.check}</span>}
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
          </>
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
        <div className="mira-shot mira-live mira-app">
          <div className="mira-stage" id="mira-lv-check">
            <Dialog.Overlay asChild>
              <div className="mira-dim" />
            </Dialog.Overlay>
            <Dialog.Content
              asChild
              onEscapeKeyDown={e => {
                if (editingKey !== null) {
                  e.preventDefault();
                  setEditingKey(null);
                }
              }}
            >
              {inner}
            </Dialog.Content>
          </div>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
