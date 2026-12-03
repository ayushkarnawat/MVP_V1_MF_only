import { Check, FileText, Mail, Shield, Users } from "lucide-react";
import { folioHealthCopy as copy } from "./folioHealthCopy";
import type { HealthCounts } from "./types";
import styles from "./folioHealth.module.css";

interface CountsStripProps {
  counts: HealthCounts;
}

export function CountsStrip({ counts }: CountsStripProps) {
  const tiles = [
    { id: "nominee", label: copy.tiles.nominee, count: counts.nominee_missing, tone: "neg", Icon: Users },
    { id: "kyc", label: copy.tiles.kyc, count: counts.kyc_action, tone: "warn", Icon: Shield },
    { id: "contact", label: copy.tiles.contact, count: counts.contact_differs, tone: "warn", Icon: Mail },
    { id: "missing", label: copy.tiles.missing, count: counts.missing, tone: "warn", Icon: FileText },
    { id: "good", label: copy.tiles.good, count: counts.all_good, tone: "pos", Icon: Check },
  ] as const;

  return (
    <div className={styles.countsGrid}>
      {tiles.map(({ id, label, count, tone, Icon }) => (
        <div key={id} data-testid={`mf-fh-tile-${id}`} className={styles.tileCard}>
          <div className={styles.f}>
            <span className={styles.tileIc} data-tone={tone}>
              <Icon size={17} aria-hidden="true" />
            </span>
            <div>
              <div className={styles.mid}>{count}</div>
              <div className={styles.xsBd}>{label}</div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
