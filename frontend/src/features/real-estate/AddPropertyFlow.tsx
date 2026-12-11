import { Fragment, useEffect, useId, useMemo, useRef, useState } from "react";
import { Info } from "lucide-react";
import { Modal } from "../../components/Modal";
import { sumDecimalStrings } from "../../lib/decimal";
import { formatCompactRupees, formatRupees } from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateAddCopy } from "./realEstateAddCopy";
import {
  INDIAN_STATE_NAMES,
  PropertyBasicsStep,
} from "./PropertyBasicsStep";
import { CostValueStep } from "./CostValueStep";
import { IncomeLoanStep } from "./IncomeLoanStep";
import { DuplicatePropertyBanner } from "./DuplicatePropertyBanner";
import type {
  AddPropertyFlowProps,
  PropertyFormState,
} from "./AddPropertyFlow.props";
import styles from "./AddPropertyFlow.module.css";

export function AddPropertyFlow({
  asOf,
  member,
  pinLookup,
  estimatePreview,
  stampDutyEstimate,
  onChange,
  onSave,
  onCancel,
  onUseExisting,
  initialStep = 1,
  initialValues,
  possibleDuplicates,
}: AddPropertyFlowProps) {
  const [step, setStep] = useState<1 | 2 | 3>(initialStep);
  const [formState, setFormState] = useState<PropertyFormState>(
    initialValues ?? {}
  );
  const [duplicateDismissed, setDuplicateDismissed] = useState(false);

  const handleChange = (values: PropertyFormState) => {
    setFormState(values);
    onChange?.(values);
  };

  const titleRef = useRef<HTMLHeadingElement>(null);
  const didMountRef = useRef(false);
  const nameInputId = useId();

  useEffect(() => {
    if (!didMountRef.current) {
      didMountRef.current = true;
      return;
    }
    titleRef.current?.focus();
  }, [step]);

  const step1Copy = realEstateAddCopy.step1;
  const selectedTile = realEstateAddCopy.typeTiles.find(
    (t) => t.value === formState.type
  );
  const autoName =
    selectedTile && formState.locality
      ? `${selectedTile.label} · ${formState.locality}`
      : formState.name ?? "";

  const canQuickSave = Boolean(
    formState.type &&
      formState.pin &&
      formState.purchase_price &&
      formState.purchase_month
  );

  const investedCost = useMemo(
    () =>
      sumDecimalStrings([
        formState.purchase_price || "0",
        formState.stamp_duty || "0",
        ...(formState.capital_items ?? []).map((item) => item.amount || "0"),
      ]),
    [formState.purchase_price, formState.stamp_duty, formState.capital_items]
  );

  const stateName = pinLookup
    ? INDIAN_STATE_NAMES[pinLookup.state_code] ?? pinLookup.state_code
    : undefined;

  const estimate = estimatePreview?.estimate ?? null;

  return (
    <Modal
      isOpen={true}
      onClose={onCancel}
      title={realEstateAddCopy.dialogTitle}
      titleRef={titleRef}
      variant="center"
    >
      <div className={styles.flow}>
        <nav aria-label="Steps" className={styles.steps}>
          {realEstateCopy.steps.map((label, idx) => {
            const stepNum = idx + 1;
            const isCurrent = stepNum === step;
            const isDone = stepNum < step;
            return (
              <Fragment key={label}>
                {idx > 0 && <div className={styles.stepLine} aria-hidden="true" />}
                <div
                  className={`${styles.stepItem} ${
                    isCurrent ? styles.stepActive : ""
                  } ${isDone ? styles.stepDone : ""}`}
                  aria-current={isCurrent ? "step" : undefined}
                >
                  <span className={styles.stepCircle} aria-hidden="true">
                    {isDone ? "✓" : stepNum}
                  </span>
                  {isDone && (
                    <span className={styles.srOnly}>
                      {realEstateAddCopy.stepDoneLabel}
                    </span>
                  )}
                  <span>{label}</span>
                </div>
              </Fragment>
            );
          })}
        </nav>

        {step === 1 && (
          <>
            <PropertyBasicsStep
              value={formState}
              pinLookup={pinLookup}
              onChange={handleChange}
              asOf={asOf}
            />

            <div className={styles.fgrid}>
              {stampDutyEstimate !== null && (
                <div className={styles.field}>
                  <span className={styles.label}>
                    {step1Copy.stampDutyLabel}
                  </span>
                  <div
                    className={styles.inputAuto}
                    data-testid="re-add-stamp-duty"
                  >
                    <span>
                      {formatRupees(stampDutyEstimate)} ·{" "}
                      {step1Copy.stampDutyEstimatedSuffix}
                    </span>
                    <span className={styles.autoBadge}>
                      {step1Copy.autoBadge}
                    </span>
                  </div>
                </div>
              )}

              <div className={styles.field}>
                <label htmlFor={nameInputId} className={styles.label}>
                  {step1Copy.nameLabel}
                </label>
                <div className={styles.inputAuto}>
                  <input
                    id={nameInputId}
                    type="text"
                    readOnly
                    className={styles.inputAutoInput}
                    value={autoName}
                  />
                  <span className={styles.autoBadge}>
                    {step1Copy.autoBadge}
                  </span>
                </div>
              </div>

              <div className={styles.field}>
                <span className={styles.label}>{step1Copy.ownerLabel}</span>
                <div className={styles.inputAuto} data-testid="re-add-owner">
                  <span>{member.name} · 100%</span>
                  <span className={styles.autoBadge}>
                    {step1Copy.autoBadge}
                  </span>
                </div>
                <div className={styles.hint}>{step1Copy.ownerHint}</div>
              </div>

              {estimate && (
                <div className={styles.field} data-testid="re-add-estimate">
                  <span className={styles.label}>
                    {step1Copy.valueTodayLabel}
                  </span>
                  <div className={styles.inputAuto}>
                    <span>
                      {formatCompactRupees(estimate.value)} ·{" "}
                      {step1Copy.valueTodaySuffix}
                    </span>
                    <span className={styles.autoBadge}>
                      {step1Copy.autoBadge}
                    </span>
                  </div>
                  <div className={styles.hint}>
                    {estimate.source_label} · {realEstateAddCopy.step2.illustrativeBadge}
                  </div>
                </div>
              )}
            </div>

            <div className={styles.bannerInfo}>
              <div className={styles.bannerContent}>
                <Info size={20} aria-hidden="true" className={styles.bannerIcon} />
                <span>
                  {step1Copy.quickBannerLead}
                  <strong>{step1Copy.quickBannerBold}</strong>{" "}
                  <span className={styles.bannerLink}>{step1Copy.quickBannerLink}</span>.
                </span>
              </div>
            </div>

            <div className={styles.footer}>
              <button
                type="button"
                className={styles.btnSecondary}
                onClick={onCancel}
              >
                {step1Copy.cancel}
              </button>
              <div className={styles.footerRight}>
                <button
                  type="button"
                  className={styles.btnSecondary}
                  onClick={() => setStep(2)}
                >
                  {assetsSharedCopy.steps.continue}
                </button>
                <button
                  type="button"
                  className={styles.btnPrimary}
                  disabled={!canQuickSave}
                  onClick={() => onSave(formState)}
                >
                  {step1Copy.saveProperty}
                </button>
              </div>
            </div>
          </>
        )}

        {step === 2 && (
          <>
            {possibleDuplicates &&
              possibleDuplicates.length > 0 &&
              !duplicateDismissed && (
                <DuplicatePropertyBanner
                  properties={possibleDuplicates}
                  onSame={onUseExisting}
                  onAddAnother={() => setDuplicateDismissed(true)}
                />
              )}

            <CostValueStep
              value={formState}
              investedCost={investedCost}
              estimatePreview={estimatePreview}
              stampDutyEstimate={stampDutyEstimate}
              stateName={stateName}
              onChange={handleChange}
            />

            <div className={styles.footer}>
              <button
                type="button"
                className={styles.btnSecondary}
                onClick={() => setStep(1)}
              >
                {assetsSharedCopy.steps.back}
              </button>
              <button
                type="button"
                className={styles.btnPrimary}
                onClick={() => setStep(3)}
              >
                {assetsSharedCopy.steps.continue}
              </button>
            </div>
          </>
        )}

        {step === 3 && (
          <IncomeLoanStep
            value={formState}
            onChange={handleChange}
            onSkip={() => onSave(formState)}
            onSave={() => onSave(formState)}
            onBack={() => setStep(2)}
          />
        )}
      </div>
    </Modal>
  );
}
