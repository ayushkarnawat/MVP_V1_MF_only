import { ChevronRight, ScanLine } from "lucide-react";
import { useNavigate } from "react-router";
import type { Load } from "../types";
import type { FundXray } from "../xray/xrayTypes";
import styles from "./Holdings.module.css";
import * as copy from "./holdingsViewCopy";
import { formatMaxTwoDecimals, strip } from "./holdingsViewLogic";

export interface ByFundStripProps {
  data: Load<FundXray>;
}

export function ByFundStrip({ data }: ByFundStripProps) {
  const navigate = useNavigate();

  if (data.status !== "data" || !data.data) return null;
  const facts = strip(data.data);
  if (!facts) return null;

  const title = copy.stripTitle.replace("{month}", facts.month);
  const sentence = copy.stripSentence
    .replace("{n}", String(facts.changes))
    .replace("{stock}", facts.stock)
    .replace("{direction}", facts.direction)
    .replace("{a}", formatMaxTwoDecimals(facts.before))
    .replace("{b}", formatMaxTwoDecimals(facts.after));

  return (
    <div data-testid="mf-hold-strip" className={`${styles.cd} ${styles.strip}`}>
      <span className={styles.tileIc} aria-hidden="true">
        <ScanLine size={18} />
      </span>
      <span className={styles.stripText}>
        <b>{title}</b> {sentence}
      </span>
      <button
        type="button"
        data-testid="mf-hold-strip-open"
        data-clickable=""
        data-effect="navigate"
        className={styles.btnOS}
        onClick={() => navigate("/portfolio/mutual-funds/holdings/x-ray")}
      >
        {copy.openXray}
        <ChevronRight size={14} aria-hidden="true" />
      </button>
    </div>
  );
}
