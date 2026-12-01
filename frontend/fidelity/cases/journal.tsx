import { useEffect, useState } from "react";
import { FirstVisit } from "../../src/features/journal/FirstVisit";
import { ImportJournalLine } from "../../src/features/journal/ImportJournalLine";
import { JournalWorkspace, type JournalWorkspaceProps } from "../../src/features/journal/JournalWorkspace";
import { NoteDrawer } from "../../src/features/journal/NoteDrawer";
import { TimelineView } from "../../src/features/journal/TimelineView";
import { WorthNoting } from "../../src/features/journal/WorthNoting";
import {
  IMPORT_FIRST,
  IMPORT_LATER,
  JOURNAL_TYPES,
  OVERLAP_ROW,
  REVIEW_DUE,
  SEARCH,
  TIMELINE_EVENTS,
  VERSION_HISTORY,
  WORKSPACE,
  WORTH_NOTING,
} from "../../src/features/journal/fixtures";
import type { JournalFixture, JournalNote } from "../../src/features/journal/types";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};

function workspaceProps(
  fixture: JournalFixture,
  overrides: Partial<JournalWorkspaceProps> = {},
): JournalWorkspaceProps {
  return {
    notes: fixture.notes,
    selectedNote: fixture.selected,
    types: fixture.types,
    tags: fixture.tags,
    counts: fixture.counts,
    view: "all",
    activeTypeKey: null,
    activeCustomTypeId: null,
    activeTag: null,
    query: "",
    saveState: "saved",
    conflict: null,
    today: fixture.today,
    typeMenuOpen: false,
    customTypeOpen: false,
    versionPanelOpen: false,
    versions: [],
    onNewNote: noop,
    onSelectView: noop,
    onSelectTypeFilter: noop,
    onSelectTagFilter: noop,
    onQueryChange: noop,
    onSelectNote: noop,
    onNoteChange: noop,
    onNoteReplace: noop,
    onTogglePin: noop,
    onToggleTypeMenu: noop,
    onCloseTypeMenu: noop,
    onSelectNoteType: noop,
    onOpenCustomType: noop,
    onCloseCustomType: noop,
    onCreateCustomType: noop,
    onOpenHistory: noop,
    onCloseHistory: noop,
    onRestoreVersion: noop,
    ...overrides,
  };
}

function SuggestionDraftCase() {
  useEffect(() => {
    window.dispatchEvent(
      new CustomEvent("unifolio:journal-note", {
        detail: { ...OVERLAP_ROW, source: "suggestion" },
      }),
    );
  }, []);

  return (
    <>
      <JournalWorkspace {...workspaceProps(WORKSPACE)} />
      <NoteDrawer />
    </>
  );
}

const advisorType = JOURNAL_TYPES.find((t) => t.key === "advisor_ca");
const advisorNote: JournalNote = {
  ...WORKSPACE.selected!,
  id: "advisor-template-note",
  type_key: "advisor_ca",
  title: "Annual review with CA",
  body_json: {
    type: "doc",
    content: (advisorType?.headings ?? ["What we discussed", "What we decided", "Action items"]).flatMap((h) => [
      { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: h }] },
      { type: "paragraph" },
    ]),
  },
};

function TemplateInsertCase() {
  const [ready] = useState(true);

  useEffect(() => {
    if (!ready) return;
    const editor = document.querySelector<HTMLElement>('[role="textbox"]');
    editor?.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
  }, [ready]);

  return (
    <JournalWorkspace
      {...workspaceProps(WORKSPACE, {
        selectedNote: advisorNote,
      })}
    />
  );
}

function InteractiveWorkspace({
  fixture,
  overrides = {},
}: {
  fixture: JournalFixture;
  overrides?: Partial<JournalWorkspaceProps>;
}) {
  const [typeMenuOpen, setTypeMenuOpen] = useState(false);
  const [customTypeOpen, setCustomTypeOpen] = useState(false);
  const [versionPanelOpen, setVersionPanelOpen] = useState(false);

  return (
    <JournalWorkspace
      {...workspaceProps(fixture, {
        typeMenuOpen,
        customTypeOpen,
        versionPanelOpen,
        onToggleTypeMenu: () => setTypeMenuOpen((prev) => !prev),
        onCloseTypeMenu: () => setTypeMenuOpen(false),
        onOpenCustomType: () => setCustomTypeOpen(true),
        onCloseCustomType: () => setCustomTypeOpen(false),
        onOpenHistory: () => setVersionPanelOpen(true),
        onCloseHistory: () => setVersionPanelOpen(false),
        ...overrides,
      })}
    />
  );
}

const PATH = "/portfolio/mutual-funds/journal";

export const cases: FidelityCase[] = [
  {
    id: "02/01",
    set: "02",
    state: 1,
    render: () => withApp(<JournalWorkspace {...workspaceProps(WORKSPACE)} />, { path: PATH }),
  },
  {
    id: "02/02",
    set: "02",
    state: 2,
    render: () =>
      withApp(
        <WorthNoting data={WORTH_NOTING} onDraft={noop} onSeeAll={noop} onManage={noop} />,
        { path: PATH },
      ),
  },
  {
    id: "02/03",
    set: "02",
    state: 3,
    render: () => withApp(<SuggestionDraftCase />, { path: PATH }),
  },
  {
    id: "02/05",
    set: "02",
    state: 5,
    render: () => withApp(<ImportJournalLine summary={IMPORT_LATER} />, { path: PATH }),
  },
  {
    id: "02/06",
    set: "02",
    state: 6,
    render: () =>
      withApp(
        <>
          <ImportJournalLine summary={IMPORT_FIRST} />
          <TimelineView events={TIMELINE_EVENTS} />
          <FirstVisit onStart={noop} />
        </>,
        { path: PATH },
      ),
  },
  {
    id: "02/07",
    set: "02",
    state: 7,
    clicks: ['[data-testid="mf-02-editor-type"]'],
    render: () => withApp(<InteractiveWorkspace fixture={WORKSPACE} />, { path: PATH }),
  },
  {
    id: "02/08",
    set: "02",
    state: 8,
    clicks: [
      '[data-testid="mf-02-editor-type"]',
      '[data-testid="mf-02-type-menu"] button:last-of-type',
    ],
    render: () => withApp(<InteractiveWorkspace fixture={WORKSPACE} />, { path: PATH }),
  },
  {
    id: "02/09",
    set: "02",
    state: 9,
    render: () => withApp(<TemplateInsertCase />, { path: PATH }),
  },
  {
    id: "02/10",
    set: "02",
    state: 10,
    render: () =>
      withApp(
        <JournalWorkspace
          {...workspaceProps(REVIEW_DUE, {
            view: "review_due",
            today: REVIEW_DUE.today,
          })}
        />,
        { path: PATH },
      ),
  },
  {
    id: "02/11",
    set: "02",
    state: 11,
    clicks: ['[data-testid="mf-02-history"]'],
    render: () =>
      withApp(
        <InteractiveWorkspace
          fixture={WORKSPACE}
          overrides={{ versions: VERSION_HISTORY.versions }}
        />,
        { path: PATH },
      ),
  },
  {
    id: "02/12",
    set: "02",
    state: 12,
    render: () =>
      withApp(
        <JournalWorkspace {...workspaceProps(SEARCH, { query: SEARCH.query })} />,
        { path: PATH },
      ),
  },
  {
    id: "02/13",
    set: "02",
    state: 13,
    render: () => withApp(<FirstVisit onStart={noop} />, { path: PATH }),
  },
];
