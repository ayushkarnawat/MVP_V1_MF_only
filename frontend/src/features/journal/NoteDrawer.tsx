import { useEffect, useId, useRef, useState } from "react";
import { useInRouterContext, useNavigate } from "react-router";
import { X } from "lucide-react";
import { useScope } from "../../shell";
import { paths } from "../../shell/nav/paths";
import * as api from "./api";
import { journalCopy } from "./journalCopy";
import type { EditorDoc, EditorNode, NoteCreate, NoteLink, TypeKey } from "./types";
import styles from "./journalDrawer.module.css";

interface DrawerPrefillLink {
  kind: string;
  targetId: string;
  label?: string;
}

interface DrawerPrefill {
  typeKey?: TypeKey;
  title?: string;
  links?: DrawerPrefillLink[];
  factsBlock?: EditorNode;
  eventId?: string;
  source?: string;
}

interface FactsAttrs {
  source?: string;
  months?: string[];
  common_holdings?: string[];
  shared_stocks?: string[];
}

function extractFacts(doc: EditorDoc | undefined, fallbackBlock?: EditorNode): FactsAttrs | null {
  const fromDoc = doc?.content?.find(node => node.type === "factsBlock");
  const node = fromDoc ?? (fallbackBlock?.type === "factsBlock" ? fallbackBlock : undefined);
  if (!node?.attrs) return null;
  const attrs = node.attrs;
  return {
    source: typeof attrs.source === "string" ? attrs.source : undefined,
    months: Array.isArray(attrs.months) ? attrs.months.filter((m): m is string => typeof m === "string") : undefined,
    common_holdings: Array.isArray(attrs.common_holdings)
      ? attrs.common_holdings.filter((v): v is string => typeof v === "string")
      : undefined,
    shared_stocks: Array.isArray(attrs.shared_stocks)
      ? attrs.shared_stocks.filter((s): s is string => typeof s === "string")
      : undefined,
  };
}

function buildBodyDoc(text: string, factsNode?: EditorNode): EditorDoc {
  const content: EditorNode[] = [];
  if (factsNode) content.push(factsNode);
  const paragraphs = text
    .split(/\n+/)
    .map(line => line.trim())
    .filter(Boolean)
    .map(line => ({ type: "paragraph", content: [{ type: "text", text: line }] }));
  if (paragraphs.length > 0) {
    content.push(...paragraphs);
  } else {
    content.push({ type: "paragraph" });
  }
  return { type: "doc", content };
}

function SuggestionRedirect({ to, onDone }: { to: string; onDone: () => void }) {
  const navigate = useNavigate();
  useEffect(() => {
    navigate(to);
    onDone();
  }, [navigate, to, onDone]);
  return null;
}

export function NoteDrawer() {
  const { memberId } = useScope();
  const inRouter = useInRouterContext();
  const headingId = useId();
  const drawerRef = useRef<HTMLDivElement>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);

  const [open, setOpen] = useState(false);
  const [redirectToJournal, setRedirectToJournal] = useState(false);
  const [prefill, setPrefill] = useState<DrawerPrefill | null>(null);
  const [draft, setDraft] = useState<NoteCreate | null>(null);
  const [title, setTitle] = useState("");
  const [bodyText, setBodyText] = useState("");
  const [typeKey, setTypeKey] = useState<TypeKey>("free_note");
  const [links, setLinks] = useState<NoteLink[]>([]);
  const [factsNode, setFactsNode] = useState<EditorNode | undefined>(undefined);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(false);

  const close = () => {
    setOpen(false);
    setPrefill(null);
    setDraft(null);
    setTitle("");
    setBodyText("");
    setLinks([]);
    setFactsNode(undefined);
    setSaving(false);
    setError(false);
    previousFocusRef.current?.focus();
    previousFocusRef.current = null;
  };

  useEffect(() => {
    let active = true;

    const handleIntent = (event: Event) => {
      const detail = (event as CustomEvent<DrawerPrefill | null>).detail;
      if (!detail) return;
      if (detail.source === "suggestion" || detail.eventId) {
        setOpen(false);
        if (inRouter && window.location.pathname !== paths.mutualFunds.journal()) {
          setRedirectToJournal(true);
        }
        return;
      }
      if (!previousFocusRef.current && document.activeElement instanceof HTMLElement) {
        previousFocusRef.current = document.activeElement;
      }

      setPrefill(detail);
      setDraft(null);
      setTitle(detail.title ?? "");
      setBodyText("");
      setTypeKey(detail.typeKey ?? "free_note");
      setLinks(
        (detail.links ?? []).map(item => ({
          kind: item.kind,
          target_id: item.targetId,
          label: item.label,
        })),
      );
      setFactsNode(detail.factsBlock);
      setSaving(false);
      setError(false);
      setOpen(true);

      if (detail.eventId) {
        void api
          .getEventDraft(detail.eventId)
          .then(loaded => {
            if (!active) return;
            setDraft(loaded);
            setTitle(loaded.title);
            setTypeKey(loaded.type_key);
            setLinks(loaded.links);
            const docFacts = loaded.body_doc?.content?.find(node => node.type === "factsBlock");
            if (docFacts) setFactsNode(docFacts);
          })
          .catch(() => {
            if (!active) return;
            setError(true);
          });
      }
    };

    window.addEventListener("unifolio:journal-note", handleIntent);
    return () => {
      active = false;
      window.removeEventListener("unifolio:journal-note", handleIntent);
    };
  }, []);

  useEffect(() => {
    if (!open) return;
    drawerRef.current?.focus();
  }, [open]);

  if (!open || !prefill) {
    return redirectToJournal && inRouter ? (
      <SuggestionRedirect to={paths.mutualFunds.journal()} onDone={() => setRedirectToJournal(false)} />
    ) : null;
  }

  const facts = extractFacts(draft?.body_doc, factsNode);
  const isSuggestionDraft = prefill.source === "suggestion" || Boolean(draft?.from_event_id);

  const handleSave = async () => {
    const trimmedTitle = title.trim();
    const trimmedBody = bodyText.trim();
    if (!trimmedTitle && !trimmedBody) {
      close();
      return;
    }

    setSaving(true);
    setError(false);
    try {
      await api.createNote({
        member_id: draft?.member_id ?? memberId,
        type_key: typeKey,
        title: trimmedTitle || journalCopy.newNote,
        body_doc: buildBodyDoc(bodyText, factsNode),
        links,
        note_date: draft?.note_date,
        tags: draft?.tags,
        from_event_id: draft?.from_event_id ?? prefill.eventId ?? null,
      });
      close();
    } catch {
      setSaving(false);
      setError(true);
    }
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      close();
    }
  };

  return (
    <>
      <div className={styles.backdrop} onClick={close} aria-hidden="true" />
      <div
        ref={drawerRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby={headingId}
        data-testid="mf-02-drawer"
        className={styles.drawer}
        onKeyDown={handleKeyDown}
      >
        <div className={styles.drawerHeader}>
          <h2 id={headingId} className={styles.drawerHeading}>
            {journalCopy.newNote}
          </h2>
          <button
            type="button"
            className={styles.closeBtn}
            aria-label={journalCopy.cancel}
            data-clickable=""
            data-effect="close-drawer"
            onClick={close}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        {isSuggestionDraft && (
          <div data-testid="mf-02-draft-banner" className={styles.draftBanner}>
            <span className={styles.draftBadge}>{journalCopy.draftFromSuggestion}</span>
            <span className={styles.draftUnsaved}>{journalCopy.draftUnsaved}</span>
          </div>
        )}

        <input
          type="text"
          data-testid="mf-02-editor-title"
          className={styles.titleInput}
          aria-label={journalCopy.newNote}
          value={title}
          onChange={event => setTitle(event.target.value)}
        />

        {links.length > 0 && (
          <div className={styles.chipRow}>
            {links.map(link => (
              <span key={`${link.kind}:${link.target_id}`} className={styles.linkChip}>
                {link.label ?? link.target_id}
              </span>
            ))}
          </div>
        )}

        {facts && (
          <div data-testid="mf-02-facts" className={styles.factsCard}>
            <div className={styles.factsHeader}>
              <span className={styles.factsHeading}>{journalCopy.factsHeading}</span>
              {facts.source && <span className={styles.factsSource}>{facts.source}</span>}
            </div>
            {facts.months && facts.common_holdings && (
              <table className={styles.factsTable}>
                <thead>
                  <tr>
                    <th>{journalCopy.factsHeaders[0]}</th>
                    {facts.months.map(month => (
                      <th key={month} className={styles.factsNum}>
                        {month}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>{journalCopy.commonHoldings}</td>
                    {facts.common_holdings.map((val, idx) => (
                      <td key={`${facts.months?.[idx] ?? idx}`} className={styles.factsNum}>
                        {val}
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            )}
            {facts.shared_stocks && facts.shared_stocks.length > 0 && (
              <div className={styles.factsShared}>{journalCopy.biggestShared}</div>
            )}
          </div>
        )}

        <textarea
          className={styles.bodyTextarea}
          aria-label={journalCopy.NEW_bodyLabel}
          placeholder={journalCopy.myTakePlaceholder}
          value={bodyText}
          onChange={event => setBodyText(event.target.value)}
        />

        {error && (
          <div role="alert" className={styles.errorAlert}>
            {journalCopy.NEW_saveError}
          </div>
        )}

        <div className={styles.drawerFooter}>
          <button
            type="button"
            data-testid="mf-02-draft-save"
            data-clickable=""
            data-effect="save-note"
            className={styles.saveBtn}
            disabled={saving}
            onClick={() => void handleSave()}
          >
            {saving ? journalCopy.NEW_saving : journalCopy.saveNote}
          </button>
          <button
            type="button"
            data-testid="mf-02-draft-discard"
            data-clickable=""
            data-effect="discard-draft"
            className={styles.discardBtn}
            onClick={close}
          >
            {journalCopy.discardDraft}
          </button>
        </div>
      </div>
    </>
  );
}
