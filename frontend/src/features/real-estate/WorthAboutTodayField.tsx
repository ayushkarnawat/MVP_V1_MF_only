import { useId } from "react";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateAddCopy } from "./realEstateAddCopy";
import type { WorthAboutTodayFieldProps } from "./AddPropertyFlow.props";
import styles from "./AddPropertyFlow.module.css";

export function WorthAboutTodayField({
  value,
  onChange,
  purchaseYear,
}: WorthAboutTodayFieldProps) {
  const inputId = useId();
  const hintId = useId();

  return (
    <div className={styles.field}>
      <label htmlFor={inputId} className={styles.label}>
        {realEstateCopy.todoCopy.worthToday}
      </label>
      <input
        id={inputId}
        type="text"
        inputMode="decimal"
        className={styles.input}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-describedby={purchaseYear ? hintId : undefined}
      />
      {purchaseYear && (
        <div id={hintId} className={styles.hint}>
          {realEstateAddCopy.step2.worthTodayHint.replace("{year}", purchaseYear)}
        </div>
      )}
    </div>
  );
}
