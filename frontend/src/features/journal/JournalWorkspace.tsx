import type { RefObject } from "react";
import { CustomTypeDialog } from "./CustomTypeDialog";
import { JournalNav } from "./JournalNav";
import { NoteEditor } from "./NoteEditor";
import type { SuggestionDraftPayload } from "./NoteEditor";
import { NoteList } from "./NoteList";
import { TypeMenu } from "./TypeMenu";
import { VersionPanel } from "./VersionPanel";
import type {
  CustomTypeIn,
  JournalNote,
  JournalType,
  JournalView,
  NoteChanges,
  NoteListItem,
  NoteVersion,
  SaveState,
  TypeKey,
} from "./types";
import styles from "./journal.module.css";

export interface JournalWorkspaceProps {
  notes: NoteListItem[];
  selectedNote: JournalNote | null;
  types: JournalType[];
  tags: string[];
  counts: { all: number; pinned: number; review_due: number };
  view: JournalView;
  activeTypeKey: TypeKey | null;
  activeCustomTypeId: string | null;
  activeTag: string | null;
  query: string;
  saveState: SaveState;
  conflict: JournalNote | null;
  today: string;
  typeMenuOpen: boolean;
  customTypeOpen: boolean;
  versionPanelOpen: boolean;
  versions: NoteVersion[];
  searchInputRef?: RefObject<HTMLInputElement | null>;
  onNewNote: () => void;
  onSelectView: (view: JournalView) => void;
  onSelectTypeFilter: (type: JournalType) => void;
  onSelectTagFilter: (tag: string) => void;
  onQueryChange: (q: string) => void;
  onSelectNote: (id: string) => void;
  onNoteChange: (changes: NoteChanges) => void;
  onNoteReplace: (note: JournalNote) => void;
  onTogglePin: () => void;
  onToggleTypeMenu: () => void;
  onCloseTypeMenu: () => void;
  onSelectNoteType: (type: JournalType) => void;
  onOpenCustomType: () => void;
  onCloseCustomType: () => void;
  onCreateCustomType: (input: CustomTypeIn) => void;
  onOpenHistory: () => void;
  onCloseHistory: () => void;
  onRestoreVersion: (version: number, expectedVersion: number) => void;
  onSaveSuggestionDraft?: (payload: SuggestionDraftPayload) => Promise<void> | void;
  onDiscardDraft?: () => void;
}

export function JournalWorkspace({
  notes,
  selectedNote,
  types,
  tags,
  counts,
  view,
  activeTypeKey,
  activeCustomTypeId,
  activeTag,
  query,
  saveState,
  conflict,
  today,
  typeMenuOpen,
  customTypeOpen,
  versionPanelOpen,
  versions,
  searchInputRef,
  onNewNote,
  onSelectView,
  onSelectTypeFilter,
  onSelectTagFilter,
  onQueryChange,
  onSelectNote,
  onNoteChange,
  onNoteReplace,
  onTogglePin,
  onToggleTypeMenu,
  onCloseTypeMenu,
  onSelectNoteType,
  onOpenCustomType,
  onCloseCustomType,
  onCreateCustomType,
  onOpenHistory,
  onCloseHistory,
  onRestoreVersion,
  onSaveSuggestionDraft,
  onDiscardDraft,
}: JournalWorkspaceProps) {
  return (
    <div className={styles.workspaceCard}>
      <JournalNav
        types={types}
        tags={tags}
        counts={counts}
        activeView={view}
        activeTypeKey={activeTypeKey}
        activeCustomTypeId={activeCustomTypeId}
        activeTag={activeTag}
        onNewNote={onNewNote}
        onSelectView={onSelectView}
        onSelectType={onSelectTypeFilter}
        onSelectTag={onSelectTagFilter}
        onOpenCustomType={onOpenCustomType}
      />

      <NoteList
        notes={notes}
        selectedId={selectedNote?.id ?? null}
        onSelect={onSelectNote}
        query={query}
        onQueryChange={onQueryChange}
        view={view}
        types={types}
        searchInputRef={searchInputRef}
      />

      {selectedNote ? (
        <NoteEditor
          note={selectedNote}
          types={types}
          saveState={saveState}
          conflict={conflict}
          today={today}
          onChange={onNoteChange}
          onType={onToggleTypeMenu}
          onHistory={onOpenHistory}
          onTogglePin={onTogglePin}
          onNoteReplace={onNoteReplace}
          onSaveSuggestionDraft={onSaveSuggestionDraft}
          onDiscardDraft={onDiscardDraft}
        />
      ) : (
        <div className={styles.editorPane} />
      )}

      {typeMenuOpen && selectedNote && (
        <TypeMenu
          types={types}
          selectedKey={selectedNote.type_key}
          selectedCustomId={selectedNote.custom_type_id}
          onSelect={onSelectNoteType}
          onCustom={() => {
            onCloseTypeMenu();
            onOpenCustomType();
          }}
          onClose={onCloseTypeMenu}
        />
      )}

      {customTypeOpen && (
        <CustomTypeDialog
          isOpen={customTypeOpen}
          onCreate={onCreateCustomType}
          onClose={onCloseCustomType}
        />
      )}

      {versionPanelOpen && selectedNote && (
        <VersionPanel
          note={selectedNote}
          versions={versions}
          onRestore={onRestoreVersion}
          onClose={onCloseHistory}
        />
      )}
    </div>
  );
}
