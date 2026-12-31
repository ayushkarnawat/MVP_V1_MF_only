import { useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { ApiError } from "../../../lib/apiClient";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg } from "../Icons";
import { FieldsCard } from "../jobs/FieldsCard";
import { addOutgoing, deleteOutgoing, getOutgoings } from "../miraApi";
import type { Do, Field, Lang, Point, Row, WideSheet } from "../types";

export interface MonthViewProps {
  sheet: WideSheet;
  memberId?: string | null;
  language?: Lang;
  staticMode?: boolean;
  onDo?: (d: Do) => void;
  onClose: () => void;
}

function currentIndiaMonth(): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
  }).formatToParts(new Date());
  const year = parts.find(p => p.type === "year")?.value ?? "2026";
  const month = parts.find(p => p.type === "month")?.value ?? "01";
  return `${year}-${month}`;
}

function shiftMonth(ym: string, delta: number): string {
  const fallback = currentIndiaMonth();
  const [fbY, fbM] = fallback.split("-");
  const [yStr, mStr] = ym.split("-");
  const y = Number(yStr) || Number(fbY);
  const m = (Number(mStr) || Number(fbM)) - 1 + delta;
  const d = new Date(Date.UTC(y, m, 1));
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}`;
}

function buildNextDate(ym: string, dayNum: number): string {
  const [yStr, mStr] = ym.split("-");
  const y = Number(yStr);
  const m = Number(mStr);
  const lastDay = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const clamped = Math.min(Math.max(dayNum, 1), lastDay);
  return `${yStr}-${mStr}-${String(clamped).padStart(2, "0")}`;
}

function matchesDay(row: Row, day: string): boolean {
  if (row.actions?.some(a => a.label === day || (a.do.kind === "sheet" && a.do.id === day))) {
    return true;
  }
  return new RegExp(`^${day}(?:\\D|$)`).test(row.label.trim());
}

export function MonthView({
  sheet: initialSheet,
  memberId = null,
  language = "en",
  staticMode = false,
  onDo,
  onClose,
}: MonthViewProps) {
  const copy = MIRA_COPY[language];
  const [sheet, setSheet] = useState<WideSheet>(initialSheet);
  const [month, setMonth] = useState(initialSheet.id || currentIndiaMonth());
  const [selectedDay, setSelectedDay] = useState<string | null>(null);
  const [addingPayment, setAddingPayment] = useState(false);
  const [editingFieldKey, setEditingFieldKey] = useState<string | null>(null);
  const [paymentDraft, setPaymentDraft] = useState<{
    label: string;
    amount: string;
    day: string;
    frequency: "monthly" | "annual" | "once";
  }>({ label: "", amount: "", day: "", frequency: "monthly" });
  const newFields: Field[] = [
    { key: "label", label: copy.monthWhat, value: paymentDraft.label, kind: "text", unsure: false },
    { key: "amount", label: copy.monthAmount, value: paymentDraft.amount, kind: "money", unsure: false },
    { key: "day", label: copy.monthDayOfMonth, value: paymentDraft.day, kind: "text", unsure: false },
    {
      key: "frequency",
      label: copy.monthFrequency,
      value: paymentDraft.frequency,
      kind: "choice",
      options: [
        { key: "monthly", label: copy.monthFrequencyMonthly },
        { key: "annual", label: copy.monthFrequencyAnnual },
        { key: "once", label: copy.monthFrequencyOnce },
      ],
      unsure: false,
    },
  ];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const inFlightRef = useRef(false);

  const cleanAmount = paymentDraft.amount.replace(/[₹,\s]/g, "");
  const amountOk = /^\d+(?:\.\d+)?$/.test(cleanAmount) && Number(cleanAmount) > 0;
  const trimmedDay = paymentDraft.day.trim();
  const dayNum = Number(trimmedDay);
  const dayOk = trimmedDay !== "" && Number.isInteger(dayNum) && dayNum >= 1 && dayNum <= 31;
  const canSave = paymentDraft.label.trim().length > 0 && amountOk && dayOk;

  const leftFigure = sheet.left.find(b => b.type === "figure");
  const leftChart = sheet.left.find(b => b.type === "chart");
  const rightMissing = sheet.right.find(b => b.type === "missing");
  const rightSentence = sheet.right.find(b => b.type === "sentence");
  const rightRows = sheet.right.find(b => b.type === "rows");
  const rightNext = sheet.right.find(b => b.type === "next");

  const points: Point[] = leftChart && leftChart.type === "chart" ? leftChart.points : [];
  const leadingBlanks = Number(points[0]?.y2 ?? 4);
  const days = points.filter(p => p.x !== "");

  const loadMonth = async (targetMonth: string) => {
    if (inFlightRef.current) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy(true);
    setError(null);
    setSelectedDay(null);
    try {
      const updated = await getOutgoings(targetMonth, memberId, controller.signal);
      if (!controller.signal.aborted) {
        setMonth(targetMonth);
        setSheet(updated);
      }
    } catch (err) {
      if (controller.signal.aborted) return;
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

  const handleSavePayment = async () => {
    if (inFlightRef.current || busy || !canSave) return;
    inFlightRef.current = true;
    setBusy(true);
    setError(null);
    try {
      const updated = await addOutgoing(
        {
          label: paymentDraft.label.trim(),
          amount: cleanAmount,
          frequency: paymentDraft.frequency,
          next_date: buildNextDate(month, dayNum),
          member_id: memberId ?? null,
          confirmed: true,
        },
        month,
        memberId,
      );
      setSheet(updated);
      setAddingPayment(false);
      setPaymentDraft({ label: "", amount: "", day: "", frequency: "monthly" });
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      inFlightRef.current = false;
      setBusy(false);
    }
  };

  const handleDeletePayment = async (id: string) => {
    if (inFlightRef.current || busy) return;
    inFlightRef.current = true;
    setBusy(true);
    setError(null);
    try {
      const updated = await deleteOutgoing(id, month, memberId);
      setSheet(updated);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      inFlightRef.current = false;
      setBusy(false);
    }
  };

  const allRows = rightRows && rightRows.type === "rows" ? rightRows.rows : [];
  const filteredRows = selectedDay
    ? allRows.filter(r => matchesDay(r, selectedDay))
    : allRows;

  const inner = (
    <section className="mira-ws mira-nw" aria-label={sheet.title} aria-busy={busy}>
      <header>
        <MiraRingSvg />
        <div>
          <div className="mira-n">{sheet.title}</div>
          <div className="mira-d">{sheet.subtitle}</div>
        </div>
        <span className="mira-g"></span>
        {!staticMode && (
          <>
            <button
              className="mira-ib"
              type="button"
              aria-label={copy.previousMonth}
              disabled={busy}
              onClick={() => void loadMonth(shiftMonth(month, -1))}
            >
              ‹
            </button>
            <button
              className="mira-ib"
              type="button"
              aria-label={copy.nextMonth}
              disabled={busy}
              onClick={() => void loadMonth(shiftMonth(month, 1))}
            >
              ›
            </button>
          </>
        )}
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
        {leftFigure && leftFigure.type === "figure" && (
          <>
            <div className="mira-num" style={{ marginTop: 0 }}>
              {leftFigure.value}
            </div>
            {leftFigure.caption && (
              <p className="mira-sm" style={{ margin: "2px 0 16px" }}>
                {leftFigure.caption}
              </p>
            )}
          </>
        )}
        <div className="mira-calx">
          {copy.monthWeekdays.map((d, i) => (
            <b key={i}>{d}</b>
          ))}
          {Array.from({ length: leadingBlanks }).map((_, i) => (
            <i key={`b-${i}`}></i>
          ))}
          {days.map(d => {
            const cls =
              d.tone === "warn" ? "mira-hv" : d.tone === "up" ? "mira-on" : "";
            const isSelected = selectedDay === d.x;
            if (staticMode) {
              return (
                <span key={d.x} className={cls}>
                  {d.x}
                  {d.amount && <small>{d.amount}</small>}
                </span>
              );
            }
            return (
              <span key={d.x} className={cls}>
                <button
                  type="button"
                  disabled={busy}
                  aria-pressed={isSelected}
                  onClick={() => setSelectedDay(prev => (prev === d.x ? null : d.x))}
                >
                  {d.x}
                  {d.amount && <small>{d.amount}</small>}
                </button>
              </span>
            );
          })}
        </div>
      </div>
      <div className="mira-wr">
        {error && (
          <div className="mira-miss" role="alert">
            {error}
          </div>
        )}
        {rightMissing && rightMissing.type === "missing" && (
          <div className="mira-miss" style={{ marginTop: 0 }}>
            <b>{rightMissing.title}</b>
            {rightMissing.text}
          </div>
        )}
        {rightSentence && rightSentence.type === "sentence" && (
          <p className="mira-sm">{rightSentence.text}</p>
        )}
        {filteredRows.length === 0 ? (
          !rightSentence && <p className="mira-sm">{copy.noPaymentsMonth}</p>
        ) : (
          filteredRows.map((r, i) => (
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
                {!staticMode && r.actions && r.actions.length > 0 && (
                  <div className="mira-foot">
                    {r.actions.map((act, idx) => (
                      <button
                        key={idx}
                        type="button"
                        className="mira-pl"
                        disabled={busy}
                        onClick={() => {
                          if (act.do.kind === "sheet" && act.do.sheet === "month" && act.do.id) {
                            void handleDeletePayment(act.do.id);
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
              </div>
            </div>
          ))
        )}
        {addingPayment && !staticMode && (
          <div>
            <FieldsCard
              fields={newFields}
              language={language}
              busy={busy}
              editingKey={editingFieldKey}
              onEditingKeyChange={setEditingFieldKey}
              onChange={(key, val) =>
                setPaymentDraft(prev => ({
                  ...prev,
                  [key]: val,
                }))
              }
            />
            <div className="mira-foot">
              <button
                type="button"
                className="mira-pl mira-s"
                disabled={busy || !canSave}
                onClick={() => void handleSavePayment()}
              >
                {copy.yesSave}
              </button>
              <button
                type="button"
                className="mira-pl"
                disabled={busy}
                onClick={() => setAddingPayment(false)}
              >
                {copy.cancel}
              </button>
            </div>
          </div>
        )}
        {rightNext && rightNext.type === "next" && (
          <div className="mira-foot">
            {rightNext.items.map((item, i) => (
              <button
                key={i}
                className={item.primary ? "mira-pl mira-s" : "mira-pl"}
                type="button"
                disabled={staticMode ? undefined : busy}
                tabIndex={staticMode ? -1 : undefined}
                onClick={() => {
                  if (staticMode) return;
                  if (item.do.kind === "focus") {
                    setAddingPayment(true);
                  } else if (item.do.kind === "sheet" && item.do.sheet === "month" && item.do.id) {
                    void loadMonth(item.do.id);
                  } else {
                    onDo?.(item.do);
                  }
                }}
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
            <Dialog.Content
              asChild
              onEscapeKeyDown={e => {
                if (editingFieldKey !== null) {
                  e.preventDefault();
                  setEditingFieldKey(null);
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
