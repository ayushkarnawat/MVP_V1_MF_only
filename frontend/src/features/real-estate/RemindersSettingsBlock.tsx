import { realEstateRrReminderCopy as copy } from "./realEstateRrReminderCopy";

export interface RemindersSettingsData {
  family_limit: string;
  property_value: string;
  loan_balance: string;
  sgb_maturity: string;
  early_redemption_enabled: boolean;
  privacy_note: string;
}

export type ReminderKind = "sgb_maturity" | "asset_value_stale" | "rent_renewal" | "loan_balance_stale";
export type ReminderChannel = "in_app" | "email";
export interface ReminderKindPreference { kind: ReminderKind; in_app?: boolean | null; email?: boolean | null }

export interface RemindersSettingsBlockProps {
  data: RemindersSettingsData;
  // Optional edit mode: when both are given, per-kind channel checkboxes appear.
  // The family weekly cap stays read-only (platform-wide, not a user setting).
  kinds?: ReminderKindPreference[];
  onChannelChange?: (kind: ReminderKind, channel: ReminderChannel, on: boolean) => void;
}

// Only kinds that already have an on-screen label are editable here.
const KIND_LABELS: Partial<Record<ReminderKind, keyof typeof copy.settings>> = {
  asset_value_stale: "propertyValue",
  loan_balance_stale: "loanBalance",
  sgb_maturity: "sgbMaturity",
};

export function RemindersSettingsBlock({ data, kinds, onChannelChange }: RemindersSettingsBlockProps) {
  const editable = (kinds ?? []).filter(item => KIND_LABELS[item.kind] !== undefined);
  return (
    <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4">
      <h6 className="mb-3 flex flex-wrap items-baseline justify-between gap-2 font-heading text-sm font-semibold text-[var(--ui-text)]">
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

      {onChannelChange && editable.length > 0 && <ul className="mt-2 flex flex-col gap-1 text-xs text-[var(--ui-text)]">
        {editable.map(item => {
          const label = copy.settings[KIND_LABELS[item.kind]!];
          return <li key={item.kind} className="flex items-center justify-between gap-2">
            <span>{label}</span>
            <span className="flex items-center gap-3">
              {(["in_app", "email"] as const).filter(channel => item[channel] !== null && item[channel] !== undefined).map(channel =>
                <label key={channel} className="flex items-center gap-1">
                  <input type="checkbox" checked={item[channel] === true}
                    aria-label={`${label} ${channel === "in_app" ? copy.settings.inApp : copy.settings.email}`}
                    onChange={event => onChannelChange(item.kind, channel, event.target.checked)} />
                  <span>{channel === "in_app" ? copy.settings.inApp : copy.settings.email}</span>
                </label>)}
            </span>
          </li>;
        })}
      </ul>}

      <p className="mt-2 text-xs text-[var(--ui-text-muted)]">{data.privacy_note}</p>
    </section>
  );
}
