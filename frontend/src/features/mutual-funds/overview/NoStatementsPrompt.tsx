import { FileText, Upload } from "lucide-react";
import { synopsisCopy, synopsisText } from "./synopsisCopy";

export interface NoStatementsPromptProps {
  member: { id: string; name: string; has_statements?: boolean };
  flagOn: boolean;
  openImport: (memberId: string) => void;
  onFetchMfCentral?: () => void;
}

export function NoStatementsPrompt({
  member,
  flagOn,
  openImport,
  onFetchMfCentral,
}: NoStatementsPromptProps) {
  const first = member.name.trim().split(/\s+/)[0] ?? member.name;

  return (
    <div
      data-testid="mf-01-noprompt"
      className="rounded-[14px] border border-[var(--ui-divider)] bg-[var(--ui-elevated)] px-6 py-14 text-center shadow-[var(--shadow-sm)]"
    >
      <span className="inline-grid h-14 w-14 place-items-center rounded-[16px] bg-[var(--pos-bg)] text-[var(--pos-text)]">
        <FileText size={26} aria-hidden="true" />
      </span>

      <h2 className="mt-4 font-['DM_Sans',sans-serif] text-[18px] font-semibold leading-[1.3] text-[var(--ui-text)]">
        {synopsisText(synopsisCopy.noStatementsTitle, { First: first })}
      </h2>

      <p className="mx-auto mb-5 mt-2 max-w-[460px] text-sm leading-[1.45] text-[var(--shell-text-body)]">
        {synopsisText(synopsisCopy.noStatementsBody, { First: first })}
      </p>

      <div className="flex flex-wrap items-center justify-center gap-[10px]">
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          data-testid="mf-01-noprompt-upload"
          onClick={() => openImport(member.id)}
          className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-[var(--shell-accent)] bg-[var(--shell-accent)] px-4 text-sm font-semibold text-white transition-opacity hover:opacity-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)] focus-visible:ring-offset-2 motion-reduce:transition-none"
        >
          <Upload size={16} aria-hidden="true" />
          {synopsisText(synopsisCopy.upload, { First: first })}
        </button>

        <button
          type="button"
          data-clickable=""
          data-effect="open"
          data-testid="mf-01-noprompt-cams"
          onClick={() => openImport(member.id)}
          className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-[var(--shell-border-input)] bg-[var(--ui-elevated)] px-4 text-sm font-semibold text-[var(--ui-text)] transition-colors hover:bg-[var(--ui-row-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)] focus-visible:ring-offset-2 motion-reduce:transition-none"
        >
          {synopsisCopy.requestCams}
        </button>

        {flagOn && (
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            data-testid="mf-01-noprompt-mfc"
            onClick={() => (onFetchMfCentral ? onFetchMfCentral() : openImport(member.id))}
            className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-[var(--shell-border-input)] bg-[var(--ui-elevated)] px-4 text-sm font-semibold text-[var(--ui-text)] transition-colors hover:bg-[var(--ui-row-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)] focus-visible:ring-offset-2 motion-reduce:transition-none"
          >
            {synopsisCopy.fetchMfc}
          </button>
        )}
      </div>

      {!flagOn && (
        <div
          data-testid="mf-01-noprompt-mfc-note"
          className="mt-3.5 text-[11.5px] text-[var(--ui-text-muted)]"
        >
          {synopsisCopy.mfcNote}
        </div>
      )}
    </div>
  );
}
