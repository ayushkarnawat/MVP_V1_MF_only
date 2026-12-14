import { useState } from "react";
import { AlertTriangle, Layers, PenLine, Plus, Sparkles, Users, X } from "lucide-react";
import { dismissEvent, getEventDraft } from "./api";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journalExtras.module.css";
import type { NoteCreate, WorthNotingOut } from "./types";

export interface WorthNotingProps {
  data: WorthNotingOut;
  onDraft: (draft: NoteCreate) => void;
  onSeeAll: () => void;
  onManage: () => void;
  /** Called after a card is dismissed on the server, so the host can hide an emptied strip. */
  onDismissed?: (eventId: string) => void;
}

function kindMeta(kind: string): { className: string; Icon: typeof Sparkles } {
  switch (kind) {
    case "overlap_rising":
      return { className: styles.kindOverlap, Icon: Layers };
    case "manager_changed":
      return { className: styles.kindManager, Icon: Users };
    case "new_fund":
      return { className: styles.kindNewFund, Icon: Plus };
    case "sip_stopped":
      return { className: styles.kindSip, Icon: AlertTriangle };
    default:
      return { className: styles.kindDefault, Icon: Sparkles };
  }
}

function renderEventText(text: string, kind: string) {
  if (kind !== "overlap_rising") return text;
  const match = /\b(\d+(?:\.\d+)?%)/.exec(text);
  if (!match) return text;
  const start = match.index;
  const end = start + match[0].length;
  return (
    <>
      {text.slice(0, start)}
      <b>{match[0]}</b>
      {text.slice(end)}
    </>
  );
}

export function WorthNoting({ data, onDraft, onSeeAll, onManage, onDismissed }: WorthNotingProps) {
  const [dismissedIds, setDismissedIds] = useState<Set<string>>(() => new Set());
  const [error, setError] = useState<string | null>(null);

  const visibleItems = data.items.filter((item) => !dismissedIds.has(item.event_id));

  async function handleDismiss(eventId: string) {
    setError(null);
    try {
      await dismissEvent(eventId);
      setDismissedIds((prev) => {
        const next = new Set(prev);
        next.add(eventId);
        return next;
      });
      onDismissed?.(eventId);
    } catch {
      setError(copy.NEW_saveError);
    }
  }

  async function handleNoteThis(eventId: string) {
    setError(null);
    try {
      const draft = await getEventDraft(eventId);
      onDraft(draft);
    } catch {
      setError(copy.NEW_saveError);
    }
  }

  return (
    <section className={styles.worthNoting} aria-label={copy.worthNoting}>
      <div className={styles.wnHeader}>
        <div className={styles.wnTitleGroup}>
          <span className={styles.wnIconTile}>
            <Sparkles size={18} aria-hidden="true" />
          </span>
          <div>
            <h2 className={styles.wnTitle}>{copy.worthNoting}</h2>
            <div className={styles.wnSubtitle}>{copy.worthNotingSubtitle}</div>
          </div>
        </div>
        <div className={styles.wnActions}>
          <button
            type="button"
            className={styles.linkBtn}
            data-testid="mf-02-wn-see-all"
            data-clickable=""
            data-effect="see-all"
            onClick={onSeeAll}
          >
            {copy.seeAll(data.total)}
          </button>
          <span className={styles.wnSubtitle} aria-hidden="true">·</span>
          <button
            type="button"
            className={styles.mutedBtn}
            data-clickable=""
            data-effect="manage-suggestions"
            onClick={onManage}
          >
            {copy.manage}
          </button>
        </div>
      </div>

      <div className={styles.wnGrid}>
        {visibleItems.map((item, index) => {
          const { className, Icon } = kindMeta(item.kind);
          return (
            <article key={item.event_id} className={styles.wnCard} data-testid="mf-02-wn-card">
              <div className={styles.wnCardTop}>
                <span className={`${styles.wnLabel} ${className}`}>
                  <Icon size={14} aria-hidden="true" />
                  <span>{item.label}</span>
                </span>
                <button
                  type="button"
                  className={styles.iconBtn}
                  data-testid="mf-02-wn-dismiss"
                  data-clickable=""
                  data-effect="dismiss-event"
                  aria-label={`${copy.NEW_remove} ${item.label}`}
                  onClick={() => { void handleDismiss(item.event_id); }}
                >
                  <X size={14} aria-hidden="true" />
                </button>
              </div>
              <div className={styles.wnText}>{renderEventText(item.text, item.kind)}</div>
              <div className={styles.wnCardBottom}>
                <span className={styles.wnSource}>{item.source_label}</span>
                <button
                  type="button"
                  className={index === 0 ? styles.btnSmallPrimary : styles.btnSmallOutline}
                  data-testid="mf-02-wn-note"
                  data-clickable=""
                  data-effect="open-event-draft"
                  onClick={() => { void handleNoteThis(item.event_id); }}
                >
                  <PenLine size={13} aria-hidden="true" />
                  <span>{copy.noteThis}</span>
                </button>
              </div>
            </article>
          );
        })}
      </div>

      {error ? (
        <div role="alert" className={styles.errorAlert}>
          {error}
        </div>
      ) : null}
    </section>
  );
}
