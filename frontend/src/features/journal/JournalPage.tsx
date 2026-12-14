import { JournalExportDrawer } from "../../components/reports/JournalExportDrawer";
import { ReportProgress } from "../../components/reports/ReportProgress";
import { REPORTS_COPY } from "../../components/reports/reportsCopy";
import { useReportJob } from "../../lib/reports/useReportJob";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { MutualFundsFrame } from "../mutual-funds/frame/MutualFundsFrame";
import { useScope } from "../../shell/scope/ScopeContext";
import { useNoteIntent } from "../../lib/journal/noteIntent";
import { createNote, createType, getEventDraft, getNote, getWorthNoting, listNotes, listTypes, listVersions, restoreVersion, updateNote } from "./api";
import { useAutosave } from "./editor/useAutosave";
import { FirstVisit } from "./FirstVisit";
import { journalCopy as copy } from "./journalCopy";
import { JournalWorkspace } from "./JournalWorkspace";
import { WorthNoting } from "./WorthNoting";
import type { SuggestionDraftPayload } from "./NoteEditor";
import type {
  CustomTypeIn,
  EditorDoc,
  EditorNode,
  JournalNote,
  JournalType,
  JournalView,
  NoteChanges,
  NoteCreate,
  NoteListItem,
  NoteVersion,
  TypeKey,
  WorthNotingOut,
} from "./types";
import styles from "./journal.module.css";

const DRAFT_ID = "__draft__";
const TAG_ORDER = ["tax", "review", "sip", "emergency", "education"];

function makeDraft(typeKey: TypeKey = "free_note", customTypeId: string | null = null, headings: string[] = []): JournalNote {
  const today = new Date().toISOString().slice(0, 10);
  const content: EditorDoc["content"] = headings.length
    ? headings.flatMap((h) => [
        { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: h }] },
        { type: "paragraph" },
      ])
    : [{ type: "paragraph" }];
  return {
    id: DRAFT_ID,
    type_key: typeKey,
    custom_type_id: customTypeId,
    title: "",
    excerpt: "",
    note_date: today,
    tags: [],
    chips: [],
    has_review: false,
    pinned: false,
    body_json: { type: "doc", content },
    body_text: "",
    links: [],
    review_on: null,
    snapshots: null,
    version: 1,
    word_count: 0,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    deleted_at: null,
  };
}

export function JournalPage() {
  const { memberId, viewMode } = useScope();
  const { prefill, close: clearNoteIntent } = useNoteIntent();
  const [exportTotal, setExportTotal] = useState<number | null>(null);
  const [exportOpen, setExportOpen] = useState(false);
  const report = useReportJob();
  const [notes, setNotes] = useState<NoteListItem[]>([]);
  const [allNotesSnapshot, setAllNotesSnapshot] = useState<NoteListItem[]>([]);
  const [selectedNote, setSelectedNote] = useState<JournalNote | null>(null);
  const [types, setTypes] = useState<JournalType[]>([]);
  const [view, setView] = useState<JournalView>("all");
  const [activeTypeKey, setActiveTypeKey] = useState<TypeKey | null>(null);
  const [activeCustomTypeId, setActiveCustomTypeId] = useState<string | null>(null);
  const [activeTag, setActiveTag] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [changes, setChanges] = useState<NoteChanges>({});
  const [typeMenuOpen, setTypeMenuOpen] = useState(false);
  const [customTypeOpen, setCustomTypeOpen] = useState(false);
  const [versionPanelOpen, setVersionPanelOpen] = useState(false);
  const [versions, setVersions] = useState<NoteVersion[]>([]);
  const [worthNoting, setWorthNoting] = useState<WorthNotingOut | null>(null);

  const searchInputRef = useRef<HTMLInputElement | null>(null);
  // A link such as What-If's "Save to journal" lands on ?note=<id>: open that note on the
  // first load instead of the newest one. Consumed once, so later filter changes behave normally.
  const [searchParams] = useSearchParams();
  const requestedNoteRef = useRef<string | null>(searchParams.get("note"));
  const today = useMemo(() => new Date().toISOString().slice(0, 10), []);

  const autosave = useAutosave({
    noteId: selectedNote ? selectedNote.id : DRAFT_ID,
    changes: selectedNote && !selectedNote.from_event_id ? changes : {},
    version: selectedNote?.version ?? 1,
    save: useCallback(async (id: string, payload) => {
      if (id === DRAFT_ID) {
        return createNote({
          member_id: memberId ?? null,
          type_key: selectedNote?.type_key ?? "free_note",
          custom_type_id: selectedNote?.custom_type_id ?? null,
          title: payload.title ?? selectedNote?.title ?? "",
          body_doc: payload.body_doc ?? selectedNote?.body_json ?? { type: "doc", content: [{ type: "paragraph" }] },
          links: payload.links ?? selectedNote?.links ?? [],
          note_date: selectedNote?.note_date,
          tags: payload.tags ?? selectedNote?.tags ?? [],
          review_on: payload.review_on ?? selectedNote?.review_on ?? null,
        });
      }
      return updateNote(id, payload);
    }, [memberId, selectedNote]),
  });

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      listTypes(),
      listNotes({
        view: activeTypeKey || activeTag ? undefined : view,
        q: query.trim() || undefined,
        type_key: activeTypeKey ?? undefined,
        custom_type_id: activeCustomTypeId ?? undefined,
        tag: activeTag ?? undefined,
        member_id: viewMode === "member" ? memberId ?? undefined : undefined,
      }),
    ])
      .then(([loadedTypes, loadedNotes]) => {
        if (!active) return;
        setTypes(loadedTypes);
        setNotes(loadedNotes);
        if (view === "all" && !query.trim() && !activeTypeKey && !activeTag) {
          setAllNotesSnapshot(loadedNotes);
        }
        const requested = requestedNoteRef.current;
        requestedNoteRef.current = null;
        const firstId = loadedNotes.length > 0 ? loadedNotes[0].id : null;
        const openId = requested ?? firstId;
        if (openId) {
          const load = requested
            // A stale or foreign link falls back to the newest note rather than an empty editor.
            ? getNote(requested).catch(() => (firstId ? getNote(firstId) : null))
            : getNote(openId);
          return load.then((full) => {
            if (!active) return;
            setSelectedNote((prev) => (prev?.from_event_id ? prev : full));
            setChanges({});
          });
        }
        setSelectedNote((prev) => (prev?.from_event_id ? prev : null));
        return undefined;
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [view, query, activeTypeKey, activeCustomTypeId, activeTag, memberId, viewMode]);

  // Worth noting follows the same member scope as the note list. A failed fetch only hides
  // the strip: suggestions are optional and must never block the notes workspace.
  const worthNotingMember = viewMode === "member" ? memberId ?? undefined : undefined;
  useEffect(() => {
    let active = true;
    setWorthNoting(null);
    Promise.resolve()
      .then(() => getWorthNoting(worthNotingMember))
      .then((data) => { if (active) setWorthNoting(data); })
      .catch(() => { if (active) setWorthNoting(null); });
    return () => {
      active = false;
    };
  }, [worthNotingMember]);

  const handleWorthNotingDismissed = useCallback((eventId: string) => {
    setWorthNoting((prev) => (prev ? { ...prev, items: prev.items.filter((item) => item.event_id !== eventId) } : prev));
  }, []);

  // "Note this": WorthNoting has already fetched the event draft; open it as the same
  // suggestion draft (state 3) as the prefill path below, keeping from_event_id.
  const handleWorthNotingDraft = useCallback((draft: NoteCreate) => {
    setSelectedNote({
      ...makeDraft(draft.type_key, draft.custom_type_id ?? null, []),
      title: draft.title,
      excerpt: "Draft · facts filled in…",
      note_date: draft.note_date ?? today,
      tags: draft.tags ?? [],
      links: draft.links,
      chips: draft.links.map((l) => l.label ?? l.target_id),
      body_json: draft.body_doc,
      review_on: draft.review_on ?? null,
      from_event_id: draft.from_event_id ?? "suggestion",
    });
    setChanges({});
    setTypeMenuOpen(false);
    setVersionPanelOpen(false);
  }, [today]);

  const openBlankDraft = useCallback((typeKey: TypeKey = "free_note", customTypeId: string | null = null, headings: string[] = []) => {
    setSelectedNote(makeDraft(typeKey, customTypeId, headings));
    setChanges({});
    setTypeMenuOpen(false);
    setVersionPanelOpen(false);
  }, []);

  useEffect(() => {
    if (!prefill || (prefill.source !== "suggestion" && !prefill.eventId)) return;
    let active = true;
    const baseTypeKey = (prefill.typeKey as TypeKey) ?? "fund_note";
    const baseLinks = (prefill.links ?? []).map((item) => ({
      kind: item.kind,
      target_id: item.targetId,
      label: item.label,
    }));
    const baseContent: EditorDoc["content"] = prefill.factsBlock
      ? [prefill.factsBlock as EditorNode, { type: "paragraph" }]
      : [{ type: "paragraph" }];
    const initialDraft: JournalNote = {
      ...makeDraft(baseTypeKey, null, []),
      title: prefill.title ?? "",
      excerpt: "Draft · facts filled in…",
      links: baseLinks,
      chips: baseLinks.map((l) => l.label ?? l.target_id),
      body_json: { type: "doc", content: baseContent },
      from_event_id: prefill.eventId ?? "suggestion",
    };
    setSelectedNote(initialDraft);
    setChanges({});
    setTypeMenuOpen(false);
    setVersionPanelOpen(false);
    const eventId = prefill.eventId;

    if (eventId) {
      void getEventDraft(eventId)
        .then((loaded) => {
          if (!active) return;
          setSelectedNote((prev) => prev?.id === DRAFT_ID && prev.from_event_id === eventId ? ({
            ...prev,
            type_key: loaded.type_key,
            custom_type_id: loaded.custom_type_id ?? null,
            title: loaded.title,
            note_date: loaded.note_date ?? today,
            tags: loaded.tags ?? [],
            links: loaded.links,
            chips: loaded.links.map((l) => l.label ?? l.target_id),
            body_json: loaded.body_doc,
            from_event_id: loaded.from_event_id ?? eventId,
          }) : prev);
        })
        .catch(() => {
          /* Keep initial prefill draft if event draft fetch fails. */
        })
        .finally(() => {
          if (active) clearNoteIntent();
        });
    } else {
      clearNoteIntent();
    }
    return () => {
      active = false;
    };
  }, [prefill, clearNoteIntent, today]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
        return;
      }
      if (e.key.toLowerCase() === "n" && !e.ctrlKey && !e.metaKey && !e.altKey) {
        const target = e.target as HTMLElement | null;
        if (
          target &&
          (target.tagName === "INPUT" ||
            target.tagName === "TEXTAREA" ||
            target.tagName === "SELECT" ||
            target.isContentEditable)
        ) {
          return;
        }
        e.preventDefault();
        openBlankDraft();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [openBlankDraft]);

  const counts = useMemo(() => {
    const source = allNotesSnapshot.length > 0 ? allNotesSnapshot : notes;
    return {
      all: source.length,
      pinned: source.filter((n) => n.pinned).length,
      review_due: source.filter((n) => n.has_review).length,
    };
  }, [allNotesSnapshot, notes]);

  const tags = useMemo(() => {
    const source = allNotesSnapshot.length > 0 ? allNotesSnapshot : notes;
    if (source.length === 0) return [];
    const set = new Set<string>();
    for (const item of source) {
      for (const tag of item.tags) set.add(tag);
    }
    if (selectedNote) {
      for (const tag of selectedNote.tags) set.add(tag);
    }
    return Array.from(set).sort((a, b) => {
      const ia = TAG_ORDER.indexOf(a);
      const ib = TAG_ORDER.indexOf(b);
      if (ia !== -1 && ib !== -1) return ia - ib;
      if (ia !== -1) return -1;
      if (ib !== -1) return 1;
      return a.localeCompare(b);
    });
  }, [allNotesSnapshot, notes, selectedNote]);

  const handleSelectNote = async (id: string) => {
    const full = await getNote(id);
    setSelectedNote(full);
    setChanges({});
    setVersionPanelOpen(false);
    setTypeMenuOpen(false);
  };

  const handleNoteChange = (next: NoteChanges) => {
    setChanges((prev) => ({ ...prev, ...next }));
    setSelectedNote((prev) => (prev ? { ...prev, ...next } : prev));
  };

  const handleTogglePin = () => {
    if (!selectedNote) return;
    handleNoteChange({ pinned: !selectedNote.pinned });
  };

  const handleSelectNoteType = (type: JournalType) => {
    setTypeMenuOpen(false);
    handleNoteChange({
      type_key: type.key,
      custom_type_id: type.key === "custom" ? type.id : null,
    });
  };

  const handleCreateCustomType = async (input: CustomTypeIn) => {
    const created = await createType(input);
    setTypes((prev) => [...prev, created]);
    setCustomTypeOpen(false);
  };

  const handleOpenHistory = async () => {
    if (!selectedNote || selectedNote.id === DRAFT_ID) return;
    const loaded = await listVersions(selectedNote.id);
    setVersions(loaded);
    setVersionPanelOpen(true);
  };

  const handleRestoreVersion = async (version: number, expectedVersion: number) => {
    if (!selectedNote) return;
    const restored = await restoreVersion(selectedNote.id, version, expectedVersion);
    setSelectedNote(restored);
    setChanges({});
    setVersionPanelOpen(false);
  };

  const handleFirstVisitStart = (typeKey: TypeKey) => {
    if (typeKey === "custom") {
      setCustomTypeOpen(true);
      return;
    }
    const matched = types.find((t) => t.key === typeKey);
    openBlankDraft(typeKey, null, matched?.headings ?? []);
  };

  const handleDiscardDraft = useCallback(() => {
    setChanges({});
    if (notes.length > 0) {
      void getNote(notes[0].id).then((full) => {
        setSelectedNote(full);
      });
    } else {
      setSelectedNote(null);
    }
  }, [notes]);

  const handleSaveSuggestionDraft = useCallback(async (payload: SuggestionDraftPayload) => {
    if (!selectedNote) return;
    const trimmedTitle = payload.title.trim();
    const trimmedTake = payload.myTake.trim();
    const trimmedAction = payload.action.trim();
    if (!trimmedTitle && !trimmedTake && !trimmedAction) {
      handleDiscardDraft();
      return;
    }

    const existingFacts = selectedNote.body_json.content?.find((n) => n.type === "factsBlock");
    const content: NonNullable<EditorDoc["content"]> = [];
    if (existingFacts) content.push(existingFacts);
    if (trimmedTake) {
      content.push({ type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: copy.myTake }] });
      for (const line of trimmedTake.split(/\n+/).map((s) => s.trim()).filter(Boolean)) {
        content.push({ type: "paragraph", content: [{ type: "text", text: line }] });
      }
    }
    if (trimmedAction) {
      content.push({ type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: copy.whatIllDo }] });
      content.push({
        type: "taskList",
        content: [
          {
            type: "taskItem",
            attrs: { checked: payload.actionDone },
            content: [{ type: "paragraph", content: [{ type: "text", text: trimmedAction }] }],
          },
        ],
      });
    }
    if (content.length === 0) content.push({ type: "paragraph" });

    const created = await createNote({
      member_id: memberId ?? null,
      type_key: selectedNote.type_key,
      custom_type_id: selectedNote.custom_type_id,
      title: trimmedTitle || copy.newNote,
      body_doc: { type: "doc", content },
      links: selectedNote.links,
      note_date: selectedNote.note_date,
      tags: selectedNote.tags,
      review_on: selectedNote.review_on,
      from_event_id: selectedNote.from_event_id ?? null,
    });
    const listItem: NoteListItem = {
      id: created.id,
      type_key: created.type_key,
      custom_type_id: created.custom_type_id,
      title: created.title,
      excerpt: created.excerpt,
      note_date: created.note_date,
      tags: created.tags,
      chips: created.chips,
      has_review: created.has_review,
      pinned: created.pinned,
      links: created.links,
    };
    setNotes((prev) => [listItem, ...prev]);
    setAllNotesSnapshot((prev) => [listItem, ...prev]);
    setSelectedNote(created);
    setChanges({});
  }, [selectedNote, memberId, handleDiscardDraft]);

  const displayedNotes = useMemo(() => {
    if (selectedNote?.id === DRAFT_ID && selectedNote.from_event_id) {
      return [selectedNote, ...notes];
    }
    return notes;
  }, [notes, selectedNote]);

  const showFirstVisit =
    !loading &&
    notes.length === 0 &&
    selectedNote === null &&
    view === "all" &&
    !query.trim() &&
    activeTypeKey === null &&
    activeTag === null;

  const showWorthNoting = !showFirstVisit && worthNoting !== null && worthNoting.items.length > 0;

  // Title and subtitle come from the frame's TAB_DEFS journal entry, which matches copy.title/copy.subtitle.
  return (
    <MutualFundsFrame tab="journal" actions={<button type="button" data-clickable="" data-effect="open" onClick={() => { setExportTotal(null); setExportOpen(true); }}>{REPORTS_COPY.journalTitle}</button>}>
      {showWorthNoting && worthNoting ? (
        <WorthNoting
          data={worthNoting}
          onDraft={handleWorthNotingDraft}
          onDismissed={handleWorthNotingDismissed}
          // "See all" and "Manage" have no destination yet (owner decision pending): no-ops, not invented targets.
          onSeeAll={() => {}}
          onManage={() => {}}
        />
      ) : null}
      {showFirstVisit ? (
        <FirstVisit onStart={handleFirstVisitStart} />
      ) : (
        <JournalWorkspace
          notes={displayedNotes}
          selectedNote={selectedNote}
          types={types}
          tags={tags}
          counts={counts}
          view={view}
          activeTypeKey={activeTypeKey}
          activeCustomTypeId={activeCustomTypeId}
          activeTag={activeTag}
          query={query}
          saveState={autosave.state}
          conflict={autosave.conflict}
          today={today}
          typeMenuOpen={typeMenuOpen}
          customTypeOpen={customTypeOpen}
          versionPanelOpen={versionPanelOpen}
          versions={versions}
          searchInputRef={searchInputRef}
          onNewNote={() => openBlankDraft()}
          onSelectView={(v) => {
            setActiveTypeKey(null);
            setActiveCustomTypeId(null);
            setActiveTag(null);
            setView(v);
          }}
          onSelectTypeFilter={(type) => {
            setActiveTag(null);
            setActiveTypeKey(type.key);
            setActiveCustomTypeId(type.key === "custom" ? type.id : null);
          }}
          onSelectTagFilter={(tag) => {
            setActiveTypeKey(null);
            setActiveCustomTypeId(null);
            setActiveTag((prev) => (prev === tag ? null : tag));
          }}
          onQueryChange={setQuery}
          onSelectNote={(id) => { void handleSelectNote(id); }}
          onNoteChange={handleNoteChange}
          onNoteReplace={(updated) => {
            setSelectedNote(updated);
            setChanges({});
          }}
          onTogglePin={handleTogglePin}
          onToggleTypeMenu={() => setTypeMenuOpen((prev) => !prev)}
          onCloseTypeMenu={() => setTypeMenuOpen(false)}
          onSelectNoteType={handleSelectNoteType}
          onOpenCustomType={() => setCustomTypeOpen(true)}
          onCloseCustomType={() => setCustomTypeOpen(false)}
          onCreateCustomType={(input) => { void handleCreateCustomType(input); }}
          onOpenHistory={() => { void handleOpenHistory(); }}
          onCloseHistory={() => setVersionPanelOpen(false)}
          onRestoreVersion={(v, ev) => { void handleRestoreVersion(v, ev); }}
          onSaveSuggestionDraft={handleSaveSuggestionDraft}
          onDiscardDraft={handleDiscardDraft}
        />
      )}
      <JournalExportDrawer open={exportOpen} onClose={() => setExportOpen(false)}
        filter={{ view: activeTypeKey || activeTag ? "all" : view, ...(query.trim() ? { q: query.trim() } : {}), ...(activeCustomTypeId ? { custom_type_id: activeCustomTypeId } : activeTypeKey ? { type_key: activeTypeKey } : {}), ...(activeTag ? { tag: activeTag } : {}), ...(viewMode === "member" && memberId ? { member_id: memberId } : {}) }}
        viewCount={notes.length} totalCount={exportTotal ?? allNotesSnapshot.length} onTotalCount={setExportTotal} selectedIds={selectedNote && selectedNote.id !== DRAFT_ID ? [selectedNote.id] : []}
        onCreated={job => { setExportOpen(false); void report.start("journal", {}, job); }} />
      {report.stage !== "choose" && <ReportProgress stage={report.stage} progress={report.progress} saved={report.saved} onCancel={() => void report.cancel()} onDownloadAgain={report.downloadAgain} onDone={() => void report.cancel()} onTryAgain={() => { void report.cancel(); setExportOpen(true); }} />}
      <p className={styles.standardLine}>{copy.standardLine}</p>
    </MutualFundsFrame>
  );
}
