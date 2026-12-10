import { realEstateCopy } from "./realEstateCopy";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";

export interface RealEstateEmptyStateProps {
  onAddProperty: () => void;
}

export function RealEstateEmptyState({ onAddProperty }: RealEstateEmptyStateProps) {
  const options = [
    { title: copy.emptyNeedTitle, body: copy.emptyNeedBody },
    { title: copy.emptyNoValueTitle, body: copy.emptyNoValueBody },
    { title: copy.emptyOptionalTitle, body: copy.emptyOptionalBody },
  ];

  return (
    <div className="flex flex-col items-center rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-6 py-10 text-center">
      <h2 className="font-heading text-lg font-semibold text-[var(--ui-text)]">{copy.emptyHeading}</h2>
      <p className="mt-2 max-w-xl font-body text-sm text-[var(--ui-text-muted)]">{copy.emptyBody}</p>
      <div className="mt-6 grid w-full max-w-3xl grid-cols-1 gap-4 text-left md:grid-cols-3">
        {options.map(option => (
          <div
            key={option.title}
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-4"
          >
            <div className="font-heading text-sm font-semibold text-[var(--ui-text)]">{option.title}</div>
            <p className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">{option.body}</p>
          </div>
        ))}
      </div>
      <div className="mt-6">
        <button
          type="button"
          onClick={onAddProperty}
          className="inline-flex items-center justify-center rounded-[var(--radius-md)] bg-[var(--pos)] px-4 py-2 font-heading text-sm font-semibold text-[var(--ui-on-green)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        >
          {realEstateCopy.add}
        </button>
      </div>
    </div>
  );
}
