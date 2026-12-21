import { AlertTriangle, Info } from "lucide-react";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { TaxBannersProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

export function TaxBanners({
  data,
  mfcentral,
  showCreateReportHint,
  onFetchSinceInception,
}: TaxBannersProps) {
  const unknownEntries = data.parts.flatMap((part) =>
    part.unknown.map((lot) => ({ memberName: part.name, memberId: part.member_id, lot })),
  );
  const firstUnknown = unknownEntries[0];
  const firstMissingSlab = data.slab_missing[0];

  return (
    <>
      {data.unavailable_funds?.map((fund) => (
        <div
          key={`${fund.scheme_id}-${fund.member_id ?? "all"}`}
          data-testid="mf-tg-unavailable-banner"
          className={`${styles.banner} ${styles.bannerWarn}`}
        >
          <AlertTriangle size={16} aria-hidden="true" />
          <span>
            <b>{fund.scheme_name}</b>: {fund.text || TAX_GAINS_COPY.taxUnavailable}
          </span>
        </div>
      ))}

      {data.warnings?.map((warning, index) => (
        <div
          key={`${warning}-${index}`}
          data-testid="mf-tg-warning-banner"
          className={`${styles.banner} ${styles.bannerWarn}`}
        >
          <AlertTriangle size={16} aria-hidden="true" />
          <span>{warning}</span>
        </div>
      ))}

      {unknownEntries.length > 0 && firstUnknown && (
        <div
          data-testid="mf-tg-unknown-banner"
          className={`${styles.banner} ${styles.bannerWarn}`}
        >
          <AlertTriangle size={16} aria-hidden="true" />
          <span>
            <b>
              {unknownEntries.length === 1
                ? TAX_GAINS_COPY.unknownOne
                : TAX_GAINS_COPY.unknownMany.replace("{n}", String(unknownEntries.length))}
            </b>{" "}
            {TAX_GAINS_COPY.unknownDetail
              .replace("{fund}", firstUnknown.lot.fund)
              .replace("{member}", firstUnknown.memberName)}
            {mfcentral && (
              <>
                {" "}
                <button
                  type="button"
                  data-clickable=""
                  data-effect="open"
                  className={styles.inlineBtn}
                  onClick={() => onFetchSinceInception?.(firstUnknown.memberId)}
                >
                  {TAX_GAINS_COPY.fetchSinceInception}
                </button>
              </>
            )}
          </span>
        </div>
      )}

      {data.slab_missing.length > 0 && firstMissingSlab && (
        <div
          data-testid="mf-tg-slab-banner"
          className={`${styles.banner} ${styles.bannerInfo}`}
        >
          <Info size={16} aria-hidden="true" />
          <span>
            {TAX_GAINS_COPY.slabBanner}{" "}
            <a
              href={`/profile/tax?member=${encodeURIComponent(firstMissingSlab.member_id)}`}
              className={styles.link}
            >
              {TAX_GAINS_COPY.addSlab}
            </a>{" "}
            {TAX_GAINS_COPY.slabBannerEnd}
          </span>
        </div>
      )}

      {showCreateReportHint && (
        <div
          data-testid="mf-tg-hint"
          className={`${styles.banner} ${styles.bannerInfo}`}
        >
          <Info size={16} aria-hidden="true" />
          <span>
            Need it for your CA or your ITR? <b>{TAX_GAINS_COPY.createReport}</b>{" "}
            {TAX_GAINS_COPY.createReportHint}
          </span>
        </div>
      )}
    </>
  );
}
