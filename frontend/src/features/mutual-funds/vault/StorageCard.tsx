import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import { bucketWidthPct, formatTemplate } from "./vaultLogic";
import type { VaultBucket, StorageCardProps } from "./vaultTypes";

function bucketClass(id: VaultBucket["id"]): string {
  switch (id) {
    case "statements":
      return styles.segStatements;
    case "uploads":
      return styles.segUploads;
    case "reports":
      return styles.segReports;
  }
}

export function StorageCard({ storage, onReview }: StorageCardProps) {
  return (
    <section data-testid="mf-vault-storage" className={styles.cd}>
      <div className={styles.storageHeader}>
        <div>
          <div className={styles.sourceTitle}>{vaultCopy.storage}</div>
          {storage.pct >= 90 && (
            <div className={`${styles.chip} ${styles.chipWarn}`} style={{ marginTop: 4 }}>
              {formatTemplate(vaultCopy.storageFull, { pct: storage.pct })}
            </div>
          )}
        </div>
        <div className={styles.sourceSub}>{storage.label}</div>
        {onReview && storage.pct >= 90 && <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={() => onReview()}>{vaultCopy.freeUp}</button>}
      </div>

      <div className={styles.storageBar} role="img" aria-label={storage.label}>
        {storage.buckets.map(bucket => (
          <div
            key={bucket.id}
            data-bucket={bucket.id}
            className={bucketClass(bucket.id)}
            style={{ width: bucketWidthPct(bucket.bytes, storage.limit_bytes) }}
          />
        ))}
      </div>

      <div className={styles.legend}>
        {storage.buckets.map(bucket => (
          <span key={bucket.id} className={styles.legendItem}>
            <span className={`${styles.dot} ${bucketClass(bucket.id)}`} aria-hidden="true" />
            <span>{bucket.label}</span>
          </span>
        ))}
      </div>

      {storage.free_tiles.length > 0 && (
        <div className={styles.freeGrid}>
          {storage.free_tiles.map(tile => (
            <div key={tile.id} data-testid="mf-vault-free-tile" className={styles.freeTile}>
              <div className={styles.sourceTitle}>{tile.title}</div>
              <div className={styles.sourceSub}>{tile.detail}</div>
              {onReview && <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={() => onReview(tile.id)}>{vaultCopy.review}</button>}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
