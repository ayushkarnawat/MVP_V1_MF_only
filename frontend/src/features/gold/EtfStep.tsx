import { useId, useState } from "react";
import { formatDate, formatRupees } from "../../lib/format";
import { goldAddCopy } from "./goldAddCopy";
import type { EtfScheme } from "./goldAdd.types";

export interface EtfStepValue {
  units?: string;
  scheme?: EtfScheme;
  scheme_id?: string;
  gram_factor?: string;
  [key: string]: unknown;
}

export interface EtfStepProps {
  value: EtfStepValue;
  onSearch: (query: string) => Promise<{ schemes: EtfScheme[] }>;
  onChange: (next: EtfStepValue) => void;
  hideUnits?: boolean;
}

export function EtfStep({ value, onSearch, onChange, hideUnits = false }: EtfStepProps) {
  const baseId = useId();
  const [query, setQuery] = useState(value.scheme?.name ?? "");
  const [results, setResults] = useState<EtfScheme[]>([]);
  const [pickedScheme, setPickedScheme] = useState<EtfScheme | undefined>(value.scheme);
  const [gramFactor, setGramFactor] = useState(value.scheme?.gram_factor ?? "");
  const [units, setUnits] = useState(value.units ?? "");

  const handleSearchChange = (nextQuery: string) => {
    setQuery(nextQuery);
    void onSearch(nextQuery)
      .then((res) => {
        setResults(res?.schemes ?? []);
      })
      .catch(() => {
        setResults([]);
      });
  };

  const handlePickScheme = (scheme: EtfScheme) => {
    setPickedScheme(scheme);
    setQuery(scheme.name);
    setResults([]);
    setGramFactor(scheme.gram_factor);
    onChange({
      ...value,
      scheme_id: scheme.scheme_id,
      scheme,
      gram_factor: scheme.gram_factor,
      units,
    });
  };

  const searchId = `${baseId}-search`;
  const gramFactorId = `${baseId}-gram-factor`;
  const gramFactorHintId = `${baseId}-gram-factor-hint`;
  const unitsId = `${baseId}-units`;
  const licenceHintId = `${baseId}-licence-hint`;

  return (
    <section className="space-y-[var(--space-4)]">
      <div className="flex flex-col gap-[var(--space-1)]">
        <label
          htmlFor={searchId}
          className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
        >
          {goldAddCopy.etf.name}
        </label>
        <input
          id={searchId}
          type="search"
          aria-required="true"
          value={query}
          onChange={(e) => handleSearchChange(e.target.value)}
          className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        />
      </div>

      {results.length > 0 && (
        <ul className="overflow-hidden rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)]">
          {results.map((scheme) => {
            const titleId = `${baseId}-scheme-name-${scheme.scheme_id}`;
            const descId = `${baseId}-scheme-desc-${scheme.scheme_id}`;
            return (
              <li key={scheme.scheme_id} className="border-b border-[var(--ui-divider)] last:border-b-0">
                <button
                  type="button"
                  aria-labelledby={titleId}
                  aria-describedby={descId}
                  onClick={() => handlePickScheme(scheme)}
                  className="flex w-full flex-col items-start px-[var(--space-3)] py-[var(--space-2)] text-left transition-colors duration-[var(--motion-fast)] hover:bg-[var(--ui-row-hover)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                >
                  <span
                    id={titleId}
                    className="text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]"
                  >
                    {scheme.name}
                  </span>
                  <span
                    id={descId}
                    className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
                  >
                    {goldAddCopy.etf.resultHint}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {pickedScheme && (
        <div className="grid grid-cols-1 gap-[var(--space-4)] sm:grid-cols-2">
          <div data-testid="gd-etf-gram-factor" className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={gramFactorId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.etf.gramFactor}
              </label>
              <span
                aria-hidden="true"
                className="rounded-full bg-[var(--pos-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--pos-text)]"
              >
                {goldAddCopy.auto}
              </span>
            </div>
            <div className="flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)]">
              <input
                id={gramFactorId}
                type="text"
                inputMode="decimal"
                aria-describedby={gramFactorHintId}
                value={gramFactor}
                onChange={(e) => {
                  setGramFactor(e.target.value);
                  onChange({ ...value, gram_factor: e.target.value });
                }}
                className="w-full bg-transparent text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              />
              <span aria-hidden="true" className="whitespace-nowrap text-[length:var(--type-caption-size)] text-[var(--pos-text)]">
                g
              </span>
            </div>
            <p
              id={gramFactorHintId}
              className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldAddCopy.etf.gramFactorHint}
            </p>
          </div>

          {!hideUnits && (
          <div className="flex flex-col gap-[var(--space-1)]">
            <label
              htmlFor={unitsId}
              className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
            >
              {goldAddCopy.etf.units}
            </label>
            <input
              id={unitsId}
              type="text"
              inputMode="decimal"
              aria-required="true"
              value={units}
              onChange={(e) => {
                setUnits(e.target.value);
                onChange({ ...value, units: e.target.value });
              }}
              className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>
          )}

          <div className="flex flex-col gap-[var(--space-1)] sm:col-span-2">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <span className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]">
                {goldAddCopy.etf.priceLabel}
              </span>
              <span
                aria-hidden="true"
                className="rounded-full bg-[var(--pos-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--pos-text)]"
              >
                {goldAddCopy.auto}
              </span>
            </div>
            <div
              data-testid="gd-etf-price-source"
              aria-describedby={licenceHintId}
              className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--pos-text)]"
            >
              {`${formatRupees(pickedScheme.nav)} · ${goldAddCopy.etf.priceSource} · ${formatDate(pickedScheme.nav_date)}`}
            </div>
            <p
              id={licenceHintId}
              className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldAddCopy.etf.licenceHint}
            </p>
          </div>
        </div>
      )}
    </section>
  );
}
