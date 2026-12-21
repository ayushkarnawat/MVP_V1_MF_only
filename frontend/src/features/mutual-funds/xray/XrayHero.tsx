import { ChevronRight } from "lucide-react";
import { formatPercent } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import { heroSentence, monthLong } from "./xrayLogic";
import type { FundXray, XrayMode } from "./xrayTypes";

export interface XrayHeroProps {
  xray: FundXray;
  mode: XrayMode;
  onModeChange: (mode: XrayMode) => void;
}

function formatEyebrow(xray: FundXray): string {
  const { previous_month: prev, current_month: cur } = xray.pair;
  if (!prev || !cur) return "";
  const previous = monthLong(prev);
  const current = monthLong(cur);
  const year = cur.slice(0, 4);
  if (xray.scope === "member" && xray.member_name) {
    return copy.eyebrowMember
      .replace("{name}", xray.member_name)
      .replace("{previous}", previous)
      .replace("{current}", current)
      .replace("{year}", year);
  }
  return copy.eyebrow
    .replace("{previous}", previous)
    .replace("{current}", current)
    .replace("{year}", year);
}

function formatHeroHeadline(xray: FundXray, mode: XrayMode): string {
  if (mode === "exposure") {
    return copy.exposureTitle
      .replace("{n}", String(xray.exposure.count))
      .replace("{threshold}", xray.exposure.threshold);
  }
  if (xray.funds.length === 3 && xray.hero.funds_ready === 2) {
    const unavailable = xray.funds.find(f => f.state === "holdings_not_available");
    if (unavailable) {
      return copy.heroTwoFunds
        .replace("{n}", String(xray.hero.changes_total))
        .replace("{fund}", unavailable.name);
    }
  }
  return heroSentence(xray.hero, xray.scope === "member" ? xray.member_name : null);
}

export function XrayHero({ xray, mode, onModeChange }: XrayHeroProps) {
  const printMode = usePrintMode();
  const eyebrowText = formatEyebrow(xray);
  const sentenceText = formatHeroHeadline(xray, mode);
  const chipsFootText =
    xray.scope === "member" && xray.member_name
      ? copy.chipsFootMember.replace("{name}", xray.member_name)
      : copy.chipsFoot;

  return (
    <div data-testid="mf-xr-hero" className={`${styles.cd} ${styles.heroCard}`}>
      <div className={styles.fb} style={{ alignItems: "flex-start", gap: 16 }}>
        <div style={{ minWidth: 0 }}>
          {eyebrowText && (
            <div data-testid="mf-xr-hero-eyebrow" className={styles.eyebrow}>
              {eyebrowText}
            </div>
          )}
          <div data-testid="mf-xr-hero-sentence" className={styles.h2} style={{ marginTop: 6 }}>
            {sentenceText}
          </div>
        </div>
        {!printMode && (
          <div data-testid="mf-xr-hero-switch" className={styles.seg}>
            <button
              type="button"
              data-testid="mf-xr-switch-funds"
              data-clickable
              data-effect="switch"
              aria-pressed={mode === "funds"}
              className={`${styles.segBtn} ${mode === "funds" ? styles.segBtnOn : ""}`}
              onClick={() => onModeChange("funds")}
            >
              {copy.switchFundByFund}
            </button>
            <button
              type="button"
              data-testid="mf-xr-switch-exposure"
              data-clickable
              data-effect="switch"
              aria-pressed={mode === "exposure"}
              className={`${styles.segBtn} ${mode === "exposure" ? styles.segBtnOn : ""}`}
              onClick={() => onModeChange("exposure")}
            >
              {copy.switchExposure}
            </button>
          </div>
        )}
      </div>
      {mode === "funds" && xray.hero.chips.length > 0 && (
        <div className={styles.f} style={{ gap: 8, marginTop: 12, flexWrap: "wrap" }}>
          {xray.hero.chips.map(chip => {
            const isDown = chip.delta.startsWith("-");
            return (
              <span key={chip.name} data-testid="mf-xr-chip" className={`${styles.chip} ${styles.heroChip}`}>
                {chip.name}{" "}
                <span className={`${styles.mu} ${styles.num}`}>{formatPercent(chip.before)}</span>{" "}
                <ChevronRight size={12} aria-hidden="true" />{" "}
                <b
                  className={styles.num}
                  style={{ color: isDown ? "var(--warn-text)" : "var(--pos-text)" }}
                >
                  {formatPercent(chip.after)}
                </b>
              </span>
            );
          })}
          <span className={`${styles.xs} ${styles.mu}`} style={{ alignSelf: "center" }}>
            {chipsFootText}
          </span>
        </div>
      )}
    </div>
  );
}
