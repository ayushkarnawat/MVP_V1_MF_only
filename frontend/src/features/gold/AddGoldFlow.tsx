import { Fragment, useState, type ReactNode } from "react";
import { Button } from "../../components/Button";
import { compareDecimalStrings, diffDecimalStrings } from "../../lib/decimal";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { goldCopy } from "./goldCopy";
import { goldAddCopy } from "./goldAddCopy";
import { GoldTypeStep } from "./GoldTypeStep";
import { SgbStep } from "./SgbStep";
import { EtfStep } from "./EtfStep";
import { GoldPurchaseStep } from "./GoldPurchaseStep";
import { GoldReviewStep } from "./GoldReviewStep";
import { RoughEntryPrompt } from "./RoughEntryPrompt";
import type {
  AddGoldValues,
  EtfScheme,
  GoldHoldingResponse,
  GoldMember,
  RoughPromptData,
  SeriesRow,
} from "./goldAdd.types";

export interface AddGoldFlowProps {
  members: GoldMember[];
  initialStep?: number;
  initialValues?: AddGoldValues;
  onSave: (values: AddGoldValues) => void;
  onChange?: (values: AddGoldValues) => void;
  error?: string | null;
  saving?: boolean;
  onCancel: () => void;
  roughPrompt?: RoughPromptData;
  onRoughAnswer?: (yes: boolean) => void;
  physicalStep?: ReactNode;
  onSearchSgb?: (query: string) => Promise<{ series: SeriesRow[] }>;
  onSearchEtf?: (query: string) => Promise<{ schemes: EtfScheme[] }>;
  reviewData?: GoldHoldingResponse;
}

const emptySgbSearch = async (): Promise<{ series: SeriesRow[] }> => ({ series: [] });
const emptyEtfSearch = async (): Promise<{ schemes: EtfScheme[] }> => ({ schemes: [] });

export function AddGoldFlow({
  members,
  initialStep = 1,
  initialValues = {},
  onSave,
  onChange,
  error,
  saving = false,
  onCancel: _onCancel,
  roughPrompt,
  onRoughAnswer,
  physicalStep,
  onSearchSgb = emptySgbSearch,
  onSearchEtf = emptyEtfSearch,
  reviewData,
}: AddGoldFlowProps) {
  const [step, setStep] = useState(initialStep);
  const [values, setValues] = useState<AddGoldValues>(initialValues);
  const [roughAnswer, setRoughAnswer] = useState(true);

  const mergeValues = (patch: Partial<AddGoldValues>) => {
    const next = { ...values, ...patch };
    setValues(next);
    onChange?.(next);
  };

  const canContinueStep1 = Boolean(reviewData || (values.gold_type && values.member_id));
  const canContinueStep2 = Boolean(reviewData) || (
    values.gold_type === "sgb"
      ? Boolean(values.sgb_series_id && values.grams)
      : (values.gold_type === "etf" || values.gold_type === "fund")
        ? Boolean(
            values.scheme_id &&
              (values.units || values.purchases?.some((p) => p.units.trim() !== "")),
          )
        : true
  );

  return (
    <div className="mx-auto w-full max-w-3xl space-y-[var(--space-6)] p-[var(--space-6)]">
      <ol
        data-testid="gd-add-steps"
        className="flex items-center gap-[var(--space-3)] text-[length:var(--type-caption-size)] font-semibold"
      >
        {goldCopy.steps.map((label, index) => {
          const stepNumber = index + 1;
          const isDone = stepNumber < step;
          const isCurrent = stepNumber === step;
          return (
            <Fragment key={label}>
              {index > 0 && (
                <span
                  aria-hidden="true"
                  className="h-px flex-1 bg-[var(--ui-divider)]"
                />
              )}
              <li
                aria-current={isCurrent ? "step" : undefined}
                className={`flex items-center gap-[var(--space-2)] ${
                  isCurrent ? "text-[var(--ui-text)]" : "text-[var(--ui-text-muted)]"
                }`}
              >
                <span
                  className={`inline-flex h-[var(--space-6)] w-[var(--space-6)] items-center justify-center rounded-full border text-[length:var(--type-caption-size)] font-bold ${
                    isCurrent
                      ? "border-[var(--pos)] bg-[var(--pos-bg)] text-[var(--pos-text)]"
                      : isDone
                        ? "border-[var(--pos)] bg-[var(--pos)] text-[var(--ui-on-green)]"
                        : "border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text-muted)]"
                  }`}
                >
                  {isDone ? "✓" : stepNumber}
                </span>
                <span>{label}</span>
              </li>
            </Fragment>
          );
        })}
      </ol>

      {error && <p role="alert">{error}</p>}

      {step === 1 && (
        <>
          <GoldTypeStep
            members={members}
            value={{
              gold_type: values.gold_type,
              member_id: values.member_id,
              held_in: values.held_in,
            }}
            onChange={(next) => mergeValues(next)}
          />
          <div className="flex justify-end pt-[var(--space-2)]">
            <Button
              type="button"
              variant="primary"
              disabled={!canContinueStep1}
              onClick={() => setStep(2)}
            >
              {assetsSharedCopy.steps.continue}
            </Button>
          </div>
        </>
      )}

      {step === 2 && values.gold_type === "sgb" && (
        <>
          <SgbStep
            value={values}
            onSearch={onSearchSgb}
            onChange={(next) => mergeValues(next)}
          />
          <div className="flex items-center justify-between pt-[var(--space-2)]">
            <Button type="button" variant="secondary" onClick={() => setStep(1)}>
              {assetsSharedCopy.steps.back}
            </Button>
            <Button
              type="button"
              variant="primary"
              disabled={!canContinueStep2}
              onClick={() => setStep(3)}
            >
              {assetsSharedCopy.steps.continue}
            </Button>
          </div>
        </>
      )}

      {step === 2 && (values.gold_type === "etf" || values.gold_type === "fund") && (
        <div className="space-y-[var(--space-6)]">
          <EtfStep
            value={values}
            onSearch={onSearchEtf}
            onChange={(next) => mergeValues(next)}
            hideUnits
          />
          <GoldPurchaseStep
            purchases={values.purchases ?? []}
            totals={values.totals ?? { units: "0", average_price: "0", amount: "0" }}
            onChange={(purchases) => mergeValues({ purchases })}
            onBack={() => setStep(1)}
            onReview={() => setStep(3)}
          />
        </div>
      )}

      {step === 2 && values.gold_type === "physical" && (
        <>
          {physicalStep}
          <div className="flex items-center justify-between pt-[var(--space-2)]">
            <Button type="button" variant="secondary" onClick={() => setStep(1)}>
              {assetsSharedCopy.steps.back}
            </Button>
            <Button type="button" variant="primary" onClick={() => setStep(3)}>
              {assetsSharedCopy.steps.continue}
            </Button>
          </div>
        </>
      )}

      {step === 3 && (reviewData || (canContinueStep1 && canContinueStep2)) && (
        <fieldset disabled={saving} aria-busy={saving} className="m-0 min-w-0 border-0 p-0">
        {reviewData ? <GoldReviewStep
          data={reviewData}
          onBack={() => setStep(2)}
          onSave={() => { if (!saving) onSave(values); }}
        >
          {roughPrompt && (() => {
            const rawRemainder = diffDecimalStrings(
              roughPrompt.fine_grams,
              reviewData.holding.fine_grams,
            );
            const remainingFineGrams =
              compareDecimalStrings(rawRemainder, "0") < 0 ? "0" : rawRemainder;
            return (
              <RoughEntryPrompt
                prompt={roughPrompt}
                fineGramsAdded={reviewData.holding.fine_grams}
                remainingFineGrams={remainingFineGrams}
                value={roughAnswer}
                onAnswer={(yes) => {
                  setRoughAnswer(yes);
                  onRoughAnswer?.(yes);
                }}
              />
            );
          })()}
        </GoldReviewStep> : (
          <section className="space-y-[var(--space-4)]">
            <h6 className="font-bold text-[var(--ui-text)]">{goldCopy.steps[2]}</h6>
            <dl className="space-y-[var(--space-2)] text-[length:var(--type-caption-size)]">
              {[
                [goldAddCopy.owner.label, members.find(member => member.id === values.member_id)?.name],
                [goldAddCopy.sgb.name, typeof values.investment_name === "string" ? values.investment_name : values.series?.name ?? values.scheme?.name],
                [goldAddCopy.sgb.grams, values.grams],
                [goldAddCopy.etf.units, values.units],
                [goldAddCopy.sgb.purchaseDate, values.purchase_date],
                [goldAddCopy.review.invested, values.totals?.amount],
              ].map(([label, value]) => value && (
                <div key={label} className="flex justify-between gap-[var(--space-3)]">
                  <dt className="text-[var(--ui-text-muted)]">{label}</dt>
                  <dd className="text-[var(--ui-text)]">{value}</dd>
                </div>
              ))}
            </dl>
            <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">{goldCopy.disclaimer}</p>
            <div className="flex items-center justify-between pt-[var(--space-2)]">
              <Button type="button" variant="secondary" onClick={() => setStep(2)}>{assetsSharedCopy.steps.back}</Button>
              <Button type="button" variant="primary" disabled={saving} onClick={() => { if (!saving) onSave(values); }}>{goldAddCopy.review.save}</Button>
            </div>
          </section>
        )}
        </fieldset>
      )}
    </div>
  );
}
