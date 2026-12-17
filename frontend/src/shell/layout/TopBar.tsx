import { lazy, Suspense, useState } from "react";
import { useNavigate } from "react-router";
import { PenLine, X } from "lucide-react";
import { ThemeToggle } from "../../components/ThemeToggle";
import { clearBackgroundReport, useBackgroundReport } from "../../components/reports/backgroundReports";
import { REPORTS_COPY, REPORTS_VAULT_PATH } from "../../components/reports/reportsCopy";
import { Button } from "../../components/ui/button";
import { ExportHost } from "../../features/export/ExportHost";
import { openNote } from "../../lib/journal/noteIntent";
import { AddDataMenu } from "../AddDataMenu";
import { useScope } from "../scope/ScopeContext";
import { MiraComingSoonDialog } from "../mira/MiraComingSoonDialog";
import { BellButton } from "../../features/notifications/BellButton";
import { FamilySelector } from "./FamilySelector";

const NoteDrawer = lazy(() =>
  import("../../features/journal/NoteDrawer").then(m => ({ default: m.NoteDrawer })),
);

// The pill is a soft green tint built from the shell tokens (no solid green, so no label-colour clash with the palette rule).
const MIRA_PILL = "group flex h-11 min-w-64 flex-1 items-center gap-3 rounded-xl border px-4 text-left text-sm text-[var(--shell-text)] "
  + "border-[color-mix(in_srgb,var(--shell-accent)_28%,var(--shell-card))] bg-[color-mix(in_srgb,var(--shell-accent)_10%,var(--shell-card))] "
  + "hover:bg-[color-mix(in_srgb,var(--shell-accent)_16%,var(--shell-card))] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--shell-accent)]";

export function TopBar() {
  const { viewMode, memberId, members } = useScope();
  const [miraOpen, setMiraOpen] = useState(false);
  const navigate = useNavigate();
  const bgReport = useBackgroundReport();
  const handleNewNote = () => {
    const member = viewMode === "member" && memberId ? members.find(m => m.id === memberId) : undefined;
    openNote({
      source: "topbar",
      links: viewMode === "member" && memberId
        ? [{ kind: "member", targetId: memberId, label: member?.name ?? memberId }]
        : [],
    });
  };
  return <header className="flex flex-wrap items-center gap-3 border-b border-[var(--shell-divider)] bg-[var(--shell-card)] px-6 py-5 font-body text-[var(--shell-text)]">
    <button type="button" aria-label="Ask Mira" onClick={() => setMiraOpen(true)} className={MIRA_PILL}>
      <span data-testid="mira-spark" aria-hidden="true" className="text-[var(--shell-accent)]">✦</span>
      <span className="font-semibold">Ask Mira</span>
      <span className="truncate text-[var(--shell-text-secondary)]">Ask anything about your funds…</span>
    </button>
    <div className="ml-auto flex flex-wrap items-center gap-3">
      {bgReport && (
        <div
          data-testid="qf-rp-bg-chip"
          role="status"
          onKeyDown={(e) => {
            if (e.key === "Escape" && bgReport.stage !== "creating") clearBackgroundReport();
          }}
          className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium ${
            bgReport.stage === "failed"
              ? "bg-[var(--neg-bg)] text-[var(--neg-text)]"
              : "bg-[var(--pos-bg)] text-[var(--pos-text)]"
          }`}
        >
          {bgReport.stage === "creating" && (
            <span>
              {REPORTS_COPY.bgPreparing.replace("{percent}", String(Math.round(bgReport.percent)))}
            </span>
          )}
          {bgReport.stage === "saved" && (
            <>
              <span>{REPORTS_COPY.bgReady}</span>
              <button
                type="button"
                onClick={() => {
                  bgReport.downloadAgain?.();
                  clearBackgroundReport();
                  void navigate(REPORTS_VAULT_PATH);
                }}
                className="font-semibold underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
              >
                {REPORTS_COPY.bgOpen}
              </button>
              <button
                type="button"
                aria-label="Dismiss"
                onClick={() => clearBackgroundReport()}
                className="rounded p-0.5 hover:opacity-80 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
              >
                <X size={12} aria-hidden="true" />
              </button>
            </>
          )}
          {bgReport.stage === "failed" && (
            <>
              <span>{REPORTS_COPY.failed}</span>
              <button
                type="button"
                aria-label="Dismiss"
                onClick={() => clearBackgroundReport()}
                className="rounded p-0.5 hover:opacity-80 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
              >
                <X size={12} aria-hidden="true" />
              </button>
            </>
          )}
        </div>
      )}
      <ExportHost />
      <FamilySelector />
      <AddDataMenu />
      <BellButton />
      <Button
        variant="outline"
        data-testid="mf-02-topbar-note"
        aria-label="New note"
        onClick={handleNewNote}
        className="rounded-xl border-[var(--shell-border-input)] text-[var(--shell-text)] hover:bg-[var(--shell-page)] focus-visible:ring-[var(--shell-accent)]"
      >
        <PenLine size={14} aria-hidden="true" />
        <span>New note</span>
      </Button>
      <span role="separator" aria-orientation="vertical" className="h-6 w-px bg-[var(--shell-border-input)]" />
      <ThemeToggle />
    </div>
    <MiraComingSoonDialog open={miraOpen} onOpenChange={setMiraOpen} />
    <Suspense fallback={null}>
      <NoteDrawer />
    </Suspense>
  </header>;
}
