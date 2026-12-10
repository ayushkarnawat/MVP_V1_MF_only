import { realEstateRrReminderCopy as copy } from "./realEstateRrReminderCopy";

export interface RemindersSettingsData {
  family_limit: string;
  property_value: string;
  loan_balance: string;
  sgb_maturity: string;
  early_redemption_enabled: boolean;
  privacy_note: string;
}

export interface RemindersSettingsBlockProps {
  data: RemindersSettingsData;
}

export function RemindersSettingsBlock({ data }: RemindersSettingsBlockProps) {
  return (
    <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4">
      <h6 className="mb-3 flex flex-wrap items-baseline gap-2 font-heading text-sm font-semibold text-[var(--ui-text)]">
        <span>{copy.settings.title}</span>
        <span className="text-xs font-normal text-[var(--ui-text-muted)]">
          {copy.settings.scope}
        </span>
      </h6>

      <dl className="flex flex-col divide-y divide-[var(--ui-divider)] text-xs">
        <div className="flex items-center justify-between gap-2 py-1.5">
          <dt className="text-[var(--ui-text-muted)]">{copy.settings.atMost}</dt>
          <dd className="font-semibold text-[var(--ui-text)]">{data.family_limit}</dd>
        </div>
        <div className="flex items-center justify-between gap-2 py-1.5">
          <dt className="text-[var(--ui-text-muted)]">{copy.settings.propertyValue}</dt>
          <dd className="font-semibold text-[var(--ui-text)]">{data.property_value}</dd>
        </div>
        <div className="flex items-center justify-between gap-2 py-1.5">
          <dt className="text-[var(--ui-text-muted)]">{copy.settings.loanBalance}</dt>
          <dd className="font-semibold text-[var(--ui-text)]">{data.loan_balance}</dd>
        </div>
        <div className="flex items-center justify-between gap-2 py-1.5">
          <dt className="text-[var(--ui-text-muted)]">{copy.settings.sgbMaturity}</dt>
          <dd className="font-semibold text-[var(--ui-text)]">{data.sgb_maturity}</dd>
        </div>
        <div className="flex items-center justify-between gap-2 py-1.5">
          <dt className="text-[var(--ui-text-muted)]">{copy.settings.sgbWindow}</dt>
          <dd className="font-semibold text-[var(--ui-text)]">
            {!data.early_redemption_enabled && (
              <>
                <span>{copy.settings.off}</span>{" "}
                <span className="font-normal text-[var(--ui-text-muted)]">
                  {copy.settings.offHint}
                </span>
              </>
            )}
          </dd>
        </div>
      </dl>

      <p className="mt-2 text-xs text-[var(--ui-text-muted)]">{data.privacy_note}</p>
    </section>
  );
}
