import { BookOpen, Calculator, FileText } from "lucide-react";
import type { ReportKind } from "../../lib/reports/reportsTypes";
import { REPORT_KIND_CARDS } from "./reportsCopy";
import styles from "./reports.module.css";

function KindIcon({ kind }: { kind: ReportKind }) {
  if (kind === "journal") return <BookOpen size={18} aria-hidden="true" />;
  if (kind === "what_if") return <Calculator size={18} aria-hidden="true" />;
  return <FileText size={18} aria-hidden="true" />;
}

export function ReportKindCards() {
  return (
    <div className={styles.grid3}>
      {REPORT_KIND_CARDS.map((card) => (
        <div key={card.kind} data-testid="mf-rp-kind-card" className={styles.cd}>
          <div className={styles.tileIc}>
            <KindIcon kind={card.kind} />
          </div>
          <h3 className={styles.cardTitle}>{card.title}</h3>
          <p className={styles.cardDetail}>{card.detail}</p>
        </div>
      ))}
    </div>
  );
}
