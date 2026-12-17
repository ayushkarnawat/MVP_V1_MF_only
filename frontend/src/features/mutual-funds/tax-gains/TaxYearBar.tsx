import { FileText } from "lucide-react";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { TaxYearBarProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

export function TaxYearBar({ data, onYearChange, onCreateReport }: TaxYearBarProps) {
  const years = data.available_years.includes(data.tax_year)
    ? data.available_years
    : [data.tax_year, ...data.available_years];

  return (
    <div className={styles.yearBar}>
      <div className={styles.yearGroup}>
        <select
          data-testid="mf-tg-year"
          aria-label="Tax year"
          className={styles.select}
          value={data.tax_year}
          onChange={(e) => onYearChange(e.target.value)}
        >
          {years.map((year) => (
            <option key={year} value={year}>
              {year === data.tax_year
                ? data.year_label
                : TAX_GAINS_COPY.year.replace("{year}", year)}
            </option>
          ))}
        </select>
        <span data-testid="mf-tg-rules" className={styles.rules}>
          {(data.rules_ca_reviewed === false ? TAX_GAINS_COPY.rulesChanged : TAX_GAINS_COPY.rules).replace("{version}", data.rule_version)}
        </span>
      </div>

      <button
        type="button"
        data-testid="mf-tg-create-report"
        data-clickable=""
        data-effect="open"
        className={styles.btn}
        onClick={onCreateReport}
      >
        <FileText size={15} aria-hidden="true" />
        {TAX_GAINS_COPY.createReport}
      </button>
    </div>
  );
}
