import { Plus } from "lucide-react";
import { Button } from "../../components/Button";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";

export interface GoldEmptyStateProps {
  onAddGold: () => void;
  onImportStatement: () => void;
}

export function GoldEmptyState({ onAddGold, onImportStatement }: GoldEmptyStateProps) {
  return (
    <div className="space-y-4">
      <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {goldDashboardCopy.empty.badge}
      </p>
      <div className="rounded-[var(--radius-lg)] border border-dashed border-[var(--ui-border)] bg-[linear-gradient(180deg,var(--warn-bg),var(--ui-elevated)_80%)] p-6 text-center space-y-6">
        <div className="mx-auto max-w-md space-y-2">
          <h2 className="font-heading text-lg font-bold text-[var(--ui-text)]">
            {goldDashboardCopy.empty.title}
          </h2>
          <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {goldDashboardCopy.empty.subtitle}
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="flex flex-col items-center justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
            <div className="space-y-1">
              <p className="font-heading text-sm font-bold text-[var(--ui-text)]">
                {goldDashboardCopy.empty.fundsTitle}
              </p>
              <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {goldDashboardCopy.empty.fundsBody}
              </p>
            </div>
            <Button type="button" variant="secondary" size="sm" onClick={onImportStatement}>
              {goldDashboardCopy.empty.import}
            </Button>
          </div>

          <div className="flex flex-col items-center justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
            <div className="space-y-1">
              <p className="font-heading text-sm font-bold text-[var(--ui-text)]">
                {goldDashboardCopy.empty.handTitle}
              </p>
              <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {goldDashboardCopy.empty.handBody}
              </p>
            </div>
            <Button type="button" variant="primary" size="sm" onClick={onAddGold}>
              <Plus aria-hidden="true" className="mr-1.5 h-3.5 w-3.5" />
              {goldCopy.add}
            </Button>
          </div>

          <div className="flex flex-col items-center justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 opacity-60 shadow-[var(--shadow-sm)]">
            <div className="space-y-1">
              <p className="font-heading text-sm font-bold text-[var(--ui-text)]">
                {goldDashboardCopy.empty.dematTitle}
              </p>
              <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {goldDashboardCopy.empty.dematBody}
              </p>
            </div>
            <button
              type="button"
              disabled
              aria-label={goldDashboardCopy.empty.dematTitle}
              className="inline-flex cursor-not-allowed items-center rounded-full border border-[var(--ui-disabled-border)] px-2.5 py-0.5 text-[length:var(--type-caption-size)] font-bold text-[var(--ui-disabled-text)]"
            >
              <span>{goldDashboardCopy.empty.comingSoon}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
