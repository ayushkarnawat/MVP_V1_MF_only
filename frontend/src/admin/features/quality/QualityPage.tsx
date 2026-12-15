import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { DifferenceAction, QualityTiles, QueueRow } from "../../lib/adminModulesTypes";
import type { AdminMe, TodayTile } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { fetchQuality, fetchQueue, resolveDifference } from "./qualityApi";
import { qualityCopy as copy } from "./qualityCopy";
import "./qualityPage.css";

// What the backend accepts per kind (services/admin/quality.py resolve): "seen" for a near link,
// add or discard for a held folio. "Link" needs a target transaction this dialog cannot pick yet, and
// "units differ" rows are information only, so they get no button rather than a request that fails.
function actionsFor(kind: string): DifferenceAction[] {
  if (kind === "near_link") return ["seen"];
  if (kind === "held_ambiguous" || kind === "held_reversal") return ["add", "discard"];
  return [];
}

// GET /admin/api/quality sends four counts, not tiles (fix/admin-rc6: the four tiles stayed blank).
function qualityTiles(counts: QualityTiles): TodayTile[] {
  const keys = ["source_differences", "held_folios", "units_differ", "stuck_cams_requests"] as const;
  return keys.map((key, index) => {
    const value = Number((counts as Record<string, unknown>)[key] ?? 0);
    return { key, label: copy.tileLabels[index], value: String(value), tone: value > 0 && key !== "source_differences" ? "warn" : "neutral", note: copy.tileNotes[index] };
  });
}

export interface QualityInitialData {
  tiles: TodayTile[];
  rows: (QueueRow & { action_label?: string })[];
}

export interface QualityPageProps {
  initialData?: QualityInitialData;
  me?: AdminMe;
}

export function QualityPage({ initialData, me }: QualityPageProps) {
  const [tiles, setTiles] = useState<TodayTile[]>(initialData?.tiles ?? []);
  const [rows, setRows] = useState<(QueueRow & { action_label?: string })[]>(initialData?.rows ?? []);
  const [selected, setSelected] = useState<(QueueRow & { action_label?: string }) | null>(null);
  const [action, setAction] = useState<DifferenceAction>("add");
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const titleId = useId();
  const reasonId = useId();
  const hintId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  // The backend guards resolve with dataquality.run; "quality.resolve" never existed, so the button never showed.
  const canResolve = Boolean(me?.permissions.includes("dataquality.run"));

  useEffect(() => {
    if (initialData) return;
    let active = true;
    Promise.all([fetchQuality(), fetchQueue()])
      .then(([qTiles, qRows]) => {
        if (!active) return;
        setTiles(qualityTiles(qTiles));
        setRows(qRows);
      })
      .catch(() => {
        if (active) setSubmitError(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function openDialog(row: QueueRow & { action_label?: string }, button: HTMLButtonElement) {
    triggerRef.current = button;
    setSelected(row);
    setAction(actionsFor(row.kind)[0] ?? "add");
    setReason("");
    setReasonError(null);
    setSubmitError(null);
  }

  function closeDialog() {
    setSelected(null);
    setReasonError(null);
    setSubmitError(null);
    triggerRef.current?.focus();
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeDialog();
    }
  }

  async function handleSubmit() {
    if (!selected) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    setSubmitError(null);
    try {
      await resolveDifference(selected.id, { action, reason: trimmed });
      setRows((prev) => prev.filter((item) => item.id !== selected.id));
      setStatusMessage(copy.NEW_saved);
      closeDialog();
    } catch {
      setSubmitError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  const kpiItems: KpiTileItem[] = tiles.map((tile, index) => ({
    key: tile.key,
    label: copy.tileLabels[index] ?? tile.label,
    value: tile.value,
    tone: tile.tone === "warn" ? "neutral" : tile.tone,
    note: copy.tileNotes[index] ?? tile.note,
  }));

  const optionLabels: Record<DifferenceAction, string> = { add: copy.NEW_add, link: copy.NEW_link, discard: copy.NEW_discard, seen: copy.seen };
  const actionOptions = actionsFor(selected?.kind ?? "").map((value) => ({ value, label: optionLabels[value] }));

  const tableRows = rows.map((row) => {
    const label =
      row.action_label ??
      (row.action === "resolve" ? copy.resolve : row.action === "open" ? copy.open : copy.seen);
    return [
      row.account_label,
      row.folio_label,
      row.what,
      row.side_a.text,
      row.side_b.text,
      canResolve && actionsFor(row.kind).length > 0 ? (
        <button
          type="button"
          className="ufa-q-lnk"
          data-testid={row.action === "resolve" ? "mf-ad-quality-resolve" : undefined}
          data-clickable=""
          data-effect="open-resolve-difference"
          onClick={(event) => openDialog(row, event.currentTarget)}
        >
          {label}
        </button>
      ) : null,
    ];
  });

  return (
    <div>
      <div className="ufa-q-ph">
        <div>
          <h1 className="ufa-q-h1">{copy.title}</h1>
          <div className="ufa-q-sub">{copy.subtitle}</div>
        </div>
      </div>

      {statusMessage ? (
        <div className="ufa-q-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      <KpiTiles columns={4} tileTestId="mf-ad-quality-tile" tiles={kpiItems} />

      <DataTable
        heads={[...copy.headers]}
        rows={tableRows}
        rowTestIds={rows.map(() => "mf-ad-quality-row")}
        empty={<div className="ufa-q-empty">{copy.NEW_empty}</div>}
      />

      {selected ? (
        <>
          <div className="ufa-q-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ufa-q-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={titleId} className="ufa-h2">
              {copy.NEW_resolveTitle}
            </h2>
            <div className="ufa-q-summary">
              <div>
                <strong>{selected.account_label}</strong> · {selected.folio_label}
              </div>
              <div>{selected.what}</div>
              <div>
                {selected.side_a.label ?? copy.headers[3]}: {selected.side_a.text}
              </div>
              <div>
                {selected.side_b.label ?? copy.headers[4]}: {selected.side_b.text}
              </div>
            </div>

            <div className="ufa-q-radios" role="radiogroup" aria-label={copy.NEW_resolveTitle}>
              {actionOptions.map((opt) => (
                <label key={opt.value} className="ufa-q-radio">
                  <input
                    type="radio"
                    name="quality-action"
                    value={opt.value}
                    checked={action === opt.value}
                    onChange={() => setAction(opt.value)}
                  />
                  <span>{opt.label}</span>
                </label>
              ))}
            </div>

            <div>
              <div className="ufa-lbl">
                <label htmlFor={reasonId}>{copy.NEW_reason}</label>
              </div>
              <textarea
                id={reasonId}
                required
                aria-describedby={hintId}
                aria-invalid={reasonError ? true : undefined}
                className={`ufa-inp ufa-reason-ta${reasonError ? " is-err" : ""}`}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
              <div id={hintId} className="ufa-hint">
                {selected.folio_label}
              </div>
              {reasonError ? (
                <div role="alert" className="ufa-hint ufa-hint-err">
                  {reasonError}
                </div>
              ) : null}
            </div>

            {submitError ? (
              <Banner tone="neg" role="alert">
                {submitError}
              </Banner>
            ) : null}

            <div className="ufa-q-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable=""
                data-effect="cancel-resolve-difference"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                disabled={submitting}
                data-clickable=""
                data-effect="submit-resolve-difference"
                onClick={handleSubmit}
              >
                {copy.NEW_save}
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
