import { AlertTriangle } from "lucide-react";
import { formatCompactRupees } from "../../lib/format";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateAddCopy } from "./realEstateAddCopy";
import type { DuplicatePropertyBannerProps } from "./AddPropertyFlow.props";
import styles from "./AddPropertyFlow.module.css";

export function DuplicatePropertyBanner({
  properties,
  onSame,
  onAddAnother,
}: DuplicatePropertyBannerProps) {
  if (properties.length === 0) return null;
  const first = properties[0];
  const sentence = realEstateAddCopy.duplicate.sentence
    .replace("{name}", first.name)
    .replace("{type}", first.type)
    .replace("{pin}", first.pin ?? "")
    .replace("{amount}", formatCompactRupees(first.invested));

  return (
    <div role="alert" className={styles.bannerWarn}>
      <div className={styles.bannerContent}>
        <AlertTriangle size={16} aria-hidden="true" />
        <span>
          <strong>{realEstateCopy.todoCopy.duplicate}</strong>{" "}
          <span>{sentence}</span>
        </span>
      </div>
      <div className={styles.bannerActions}>
        <button
          type="button"
          className={styles.linkBtn}
          onClick={() => onSame(first.id)}
        >
          {realEstateAddCopy.duplicate.sameAction}
        </button>
        <span aria-hidden="true">·</span>
        <button
          type="button"
          className={styles.linkBtn}
          onClick={onAddAnother}
        >
          {realEstateAddCopy.duplicate.addAnotherAction}
        </button>
      </div>
    </div>
  );
}
