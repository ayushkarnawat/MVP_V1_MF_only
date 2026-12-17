import { useId } from "react";
import { DatePicker } from "../../components/DatePicker";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { realEstateAddCopy } from "./realEstateAddCopy";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { IncomeLoanStepProps } from "./AddPropertyFlow.props";
import styles from "./AddPropertyFlow.module.css";

export function IncomeLoanStep({
  value,
  onChange,
  onSkip,
  onSave,
  onBack,
}: IncomeLoanStepProps) {
  const monthlyRentId = useId();
  const rentedSinceId = useId();
  const securityDepositId = useId();
  const securityDepositHintId = useId();
  const maintenanceId = useId();
  const maintenanceHintId = useId();
  const propertyTaxId = useId();
  const providerId = useId();
  const originalAmountId = useId();
  const startDateId = useId();
  const rateTenureId = useId();
  const tenureId = useId();
  const emiHintId = useId();
  const outstandingHintId = useId();

  const copy = realEstateAddCopy.step3;
  const maintenanceFreq = value.maintenance_frequency ?? "monthly";

  return (
    <div className={styles.flow}>
      <div className={styles.twoCols}>
        <div className={styles.panel}>
          <div className={styles.panelHeader}>
            <h6 className={styles.panelTitle}>{copy.rentHeading}</h6>
            {value.occupancy === "rented" && (
              <span className={styles.neutralBadge}>{copy.rentedBadge}</span>
            )}
          </div>

          <div className={styles.fgrid}>
            <div className={styles.field}>
              <label htmlFor={monthlyRentId} className={styles.label}>
                {copy.monthlyRentLabel}
              </label>
              <input
                id={monthlyRentId}
                type="text"
                inputMode="decimal"
                className={styles.input}
                value={value.monthly_rent ?? ""}
                onChange={(e) =>
                  onChange({ ...value, monthly_rent: e.target.value })
                }
              />
            </div>

            <div className={styles.field}>
              <span className={styles.label}>{copy.annualRentLabel}</span>
              <div className={styles.inputAuto}>
                <span aria-hidden="true">—</span>
                <span className={styles.autoBadge}>
                  {realEstateAddCopy.step1.autoBadge}
                </span>
              </div>
            </div>

            <div className={styles.field}>
              <label htmlFor={rentedSinceId} className={styles.label}>
                {copy.rentedSinceLabel}
              </label>
              <DatePicker
                id={rentedSinceId}
                className={styles.input}
                value={value.rented_since ?? ""}
                onChange={(nextIso) =>
                  onChange({ ...value, rented_since: nextIso })
                }
              />
            </div>

            <div className={styles.field}>
              <label htmlFor={securityDepositId} className={styles.label}>
                {copy.securityDepositLabel}
              </label>
              <input
                id={securityDepositId}
                type="text"
                inputMode="decimal"
                placeholder={copy.optionalPlaceholder}
                className={styles.input}
                value={value.security_deposit ?? ""}
                aria-describedby={securityDepositHintId}
                onChange={(e) =>
                  onChange({ ...value, security_deposit: e.target.value })
                }
              />
              <div id={securityDepositHintId} className={styles.hint}>
                {copy.securityDepositHint}
              </div>
            </div>
          </div>

          <h6 className={styles.subHeading}>{copy.yearlyCostsHeading}</h6>
          <div className={styles.fgrid}>
            <div className={styles.field}>
              <label htmlFor={maintenanceId} className={styles.label}>
                {copy.maintenanceLabel}
              </label>
              <div className={styles.inlineRow}>
                <input
                  id={maintenanceId}
                  type="text"
                  inputMode="decimal"
                  className={styles.input}
                  value={value.maintenance_amount ?? ""}
                  aria-describedby={maintenanceHintId}
                  onChange={(e) =>
                    onChange({ ...value, maintenance_amount: e.target.value })
                  }
                />
                <button
                  type="button"
                  className={styles.chip}
                  onClick={() =>
                    onChange({
                      ...value,
                      maintenance_frequency:
                        maintenanceFreq === "monthly" ? "annual" : "monthly",
                    })
                  }
                >
                  {maintenanceFreq === "monthly"
                    ? copy.maintenanceMonthly
                    : copy.maintenanceAnnual}
                </button>
              </div>
              <div id={maintenanceHintId} className={styles.hint}>
                {copy.maintenanceHint}
              </div>
            </div>

            <div className={styles.field}>
              <label htmlFor={propertyTaxId} className={styles.label}>
                {copy.propertyTaxLabel}
              </label>
              <input
                id={propertyTaxId}
                type="text"
                inputMode="decimal"
                className={styles.input}
                value={value.property_tax ?? ""}
                onChange={(e) =>
                  onChange({ ...value, property_tax: e.target.value })
                }
              />
            </div>
          </div>
        </div>

        <div className={styles.panel}>
          <div className={styles.panelHeader}>
            <h6 className={styles.panelTitle}>{copy.loanHeading}</h6>
          </div>

          <div className={styles.fgrid}>
            <div className={styles.field}>
              <label htmlFor={providerId} className={styles.label}>
                {copy.providerLabel}
              </label>
              <input
                id={providerId}
                type="text"
                className={styles.input}
                value={value.loan_provider ?? ""}
                onChange={(e) =>
                  onChange({ ...value, loan_provider: e.target.value })
                }
              />
            </div>

            <div className={styles.field}>
              <label htmlFor={originalAmountId} className={styles.label}>
                {copy.originalAmountLabel}
              </label>
              <input
                id={originalAmountId}
                type="text"
                inputMode="decimal"
                className={styles.input}
                value={value.loan_original_amount ?? ""}
                onChange={(e) =>
                  onChange({ ...value, loan_original_amount: e.target.value })
                }
              />
            </div>

            <div className={styles.field}>
              <label htmlFor={startDateId} className={styles.label}>
                {copy.startDateLabel}
              </label>
              <DatePicker
                id={startDateId}
                className={styles.input}
                value={value.loan_start_date ?? ""}
                onChange={(nextIso) =>
                  onChange({ ...value, loan_start_date: nextIso })
                }
              />
            </div>

            <div className={styles.field}>
              <label htmlFor={rateTenureId} className={styles.label}>
                {copy.rateTenureLabel}
              </label>
              <div className={styles.inlineRow}>
                <input
                  id={rateTenureId}
                  type="text"
                  inputMode="decimal"
                  className={styles.input}
                  value={value.loan_rate ?? ""}
                  onChange={(e) =>
                    onChange({ ...value, loan_rate: e.target.value })
                  }
                />
                <span aria-hidden="true">·</span>
                <label htmlFor={tenureId} className={styles.srOnly}>
                  {realEstateLoanRentCopy.solve.tenure}
                </label>
                <input
                  id={tenureId}
                  type="text"
                  inputMode="numeric"
                  className={styles.input}
                  value={value.loan_tenure_years ?? ""}
                  onChange={(e) =>
                    onChange({ ...value, loan_tenure_years: e.target.value })
                  }
                />
                <span className={styles.hint}>{realEstateLoanRentCopy.loan.years}</span>
              </div>
            </div>

            <div className={styles.field}>
              <span className={styles.label}>{copy.emiLabel}</span>
              <div className={styles.inputAuto} aria-describedby={emiHintId}>
                <span aria-hidden="true">—</span>
                <span className={styles.autoBadge}>
                  {realEstateAddCopy.step1.autoBadge}
                </span>
              </div>
              <div id={emiHintId} className={styles.hint}>
                {copy.emiHint}
              </div>
            </div>

            <div className={styles.field}>
              <span className={styles.label}>{copy.outstandingLabel}</span>
              <div
                className={styles.inputAuto}
                aria-describedby={outstandingHintId}
              >
                <span aria-hidden="true">—</span>
                <span className={styles.autoBadge}>
                  {realEstateAddCopy.step1.autoBadge}
                </span>
              </div>
              <div id={outstandingHintId} className={styles.hint}>
                {copy.outstandingHint}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className={styles.footer}>
        <button type="button" className={styles.btnSecondary} onClick={onBack}>
          {assetsSharedCopy.steps.back}
        </button>
        <div className={styles.footerRight}>
          <button type="button" className={styles.btnSecondary} onClick={onSkip}>
            {copy.skipForFuture}
          </button>
          <button type="button" className={styles.btnPrimary} onClick={onSave}>
            {copy.saveProperty}
          </button>
        </div>
      </div>
    </div>
  );
}
