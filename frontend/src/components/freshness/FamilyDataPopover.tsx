import { useRef, useState } from "react";
import { Clock, FileText, Link2, RefreshCw } from "lucide-react";
import { ageText, formatDayMonth } from "@/lib/freshness/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { FreshnessRow } from "@/lib/freshness/types";
import { UpdateMenu } from "./UpdateMenu";
import styles from "./freshness.module.css";

export interface FamilyDataPopoverProps {
  rows: FreshnessRow[];
  mfcLive: boolean;
  onUpload: (memberId: string) => void;
  onFetch: (memberId: string) => void;
  onManage: () => void;
}

const AVATAR_COLORS = [
  "var(--c3)",
  "var(--c7)",
  "var(--c5)",
  "var(--c2)",
  "var(--c4)",
  "var(--c6)",
  "var(--c1)",
];

function firstName(row: FreshnessRow): string {
  return row.name.trim().split(/\s+/)[0];
}

function isTomorrow(isoDate: string): boolean {
  const target = new Date(`${isoDate}T00:00:00`);
  const today = new Date();
  const todayUtc = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  const targetUtc = Date.UTC(target.getFullYear(), target.getMonth(), target.getDate());
  return targetUtc - todayUtc === 86400000;
}

function rowSubtitle(row: FreshnessRow, mfcLive: boolean): string {
  if (row.status === "no_statements" || !row.last_date) {
    return FR.noData;
  }
  const visibleSources = mfcLive ? row.sources : row.sources.filter((s) => s.source !== "mfcentral");
  if (visibleSources.length > 1) {
    const newest = visibleSources[0];
    const srcLabel = newest.source === "mfcentral" ? FR.mfc : "CAS";
    return FR.newest(srcLabel, formatDayMonth(newest.covered_to), ageText(row.days));
  }
  if (row.source === "mfcentral") {
    if (!mfcLive) {
      return row.days === 0 ? FR.today : `${formatDayMonth(row.last_date)} · ${ageText(row.days)}`;
    }
    if (row.days === 0 && row.fetched_at) {
      const time = row.fetched_at.slice(11, 16);
      return FR.rowMfcToday(time);
    }
    return FR.rowMfc(formatDayMonth(row.last_date), ageText(row.days));
  }
  if (row.days === 0) {
    return FR.rowCasToday(formatDayMonth(row.last_date));
  }
  return FR.rowCas(formatDayMonth(row.last_date), ageText(row.days));
}

function SourceChip({
  source,
  detail,
  mfcLive,
}: {
  source: "cas" | "mfcentral";
  detail: "detailed" | "summary" | null;
  mfcLive: boolean;
}) {
  if (source === "mfcentral") {
    if (!mfcLive) return null;
    return (
      <span className={`${styles.chip} ${styles.kInfo}`}>
        <Link2 size={11} aria-hidden="true" />
        {FR.mfc}
      </span>
    );
  }
  return (
    <span className={`${styles.chip} ${styles.kMuted}`}>
      <FileText size={11} aria-hidden="true" />
      {detail === "summary" ? FR.casSummary : FR.casDetailed}
    </span>
  );
}

export function FamilyDataPopover({ rows, mfcLive, onUpload, onFetch, onManage }: FamilyDataPopoverProps) {
  const [openMenuMemberId, setOpenMenuMemberId] = useState<string | null>(null);
  const updateBtnRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  const showDownFootnote = mfcLive && rows.some((r) => r.note === "not_responding" || r.note === "paused");
  const showBothFootnote = mfcLive && !showDownFootnote && rows.some((r) => r.sources.length > 1);
  const showMfcFootnote =
    mfcLive &&
    !showDownFootnote &&
    !showBothFootnote &&
    rows.some((r) => r.note === "wait_until" || (r.source === "mfcentral" && r.days === 0));

  return (
    <div
      role="dialog"
      aria-label={FR.popoverTitle}
      data-testid="mf-fr-popover"
      tabIndex={-1}
      className={styles.popover}
    >
      <div className={styles.popoverHeader}>
        <span className={styles.h3}>{FR.popoverTitle}</span>
        <span className={`${styles.xs} ${styles.mu}`}>{FR.popoverSub}</span>
      </div>

      {rows.map((row, index) => {
        const initial = firstName(row).charAt(0).toUpperCase();
        const avatarColor = AVATAR_COLORS[index % AVATAR_COLORS.length];
        const showUpdate = row.status === "outdated" || row.status === "due_soon";
        const isMenuOpen = openMenuMemberId === row.member_id;

        const statusLabel =
          row.status === "up_to_date" ? FR.up : row.status === "due_soon" ? FR.soon : FR.out;
        const statusIsOk = row.status === "up_to_date";

        const noteText = !mfcLive
          ? null
          : row.note === "not_responding"
            ? FR.notResponding
            : row.note === "wait_until" && row.wait_until
              ? FR.nextFetch(isTomorrow(row.wait_until) ? "tomorrow" : `from ${formatDayMonth(row.wait_until)}`)
              : row.note === "paused"
                ? FR.paused
                : null;

        return (
          <div key={row.member_id} data-testid={`mf-fr-row-${row.member_id}`} className={styles.row}>
            <div className={styles.rowLeft}>
              <span className={styles.avatar} style={{ background: avatarColor }} aria-hidden="true">
                {initial}
              </span>
              <div>
                <b className={styles.sm}>{row.name}</b>
                <div className={`${styles.xs} ${styles.mu} ${styles.subtitle}`}>{rowSubtitle(row, mfcLive)}</div>

                {row.status !== "no_statements" &&
                  (mfcLive ? row.sources : row.sources.filter((s) => s.source !== "mfcentral")).length > 1 && (
                    <div className={`${styles.chipsWrap} ${styles.sourcesList} ${styles.xs}`}>
                      {(mfcLive ? row.sources : row.sources.filter((s) => s.source !== "mfcentral")).map(
                        (src, srcIdx) => (
                          <div key={`${src.source}-${src.covered_to}`}>
                            <SourceChip source={src.source} detail={src.detail} mfcLive={mfcLive} />{" "}
                            {src.source === "mfcentral"
                              ? `fetched ${formatDayMonth(src.covered_to)}`
                              : `statement up to ${formatDayMonth(src.covered_to)}`}
                            {srcIdx === 0 && (
                              <>
                                {" "}
                                <span className={styles.b6}>{FR.used}</span>
                              </>
                            )}
                          </div>
                        ),
                      )}
                    </div>
                  )}

                {row.status !== "no_statements" &&
                  (mfcLive ? row.sources : row.sources.filter((s) => s.source !== "mfcentral")).length <= 1 &&
                  row.source && (
                    <div className={styles.chipsWrap}>
                      <SourceChip source={row.source} detail={row.detail} mfcLive={mfcLive} />
                    </div>
                  )}
              </div>
            </div>

            <div className={styles.rowRight}>
              {row.status === "no_statements" ? (
                <button
                  type="button"
                  data-clickable="true"
                  data-effect="import-statement"
                  className={`${styles.btn} ${styles.btnOutline} ${styles.btnSm}`}
                  onClick={() => onUpload(row.member_id)}
                >
                  {FR.importStatement}
                </button>
              ) : (
                <>
                  <span
                    data-testid={`mf-fr-status-${row.member_id}`}
                    className={`${styles.xs} ${styles.b6} ${styles.statusBadge} ${
                      statusIsOk ? styles.posText : styles.wrn
                    }`}
                  >
                    <span
                      className={`${styles.dot} ${statusIsOk ? styles.dotOk : styles.dotWarn}`}
                      aria-hidden="true"
                    />
                    {statusLabel}
                  </span>

                  {noteText && (
                    <span
                      data-testid={`mf-fr-note-${row.member_id}`}
                      className={`${styles.xs} ${styles.noteInline} ${
                        row.note === "not_responding" || row.note === "paused" ? styles.noteWrap : ""
                      } ${
                        row.note === "not_responding" ? styles.wrn : styles.mu
                      }`}
                    >
                      {row.note === "wait_until" && <Clock size={12} aria-hidden="true" />}
                      {noteText}
                    </span>
                  )}

                  {showUpdate && (
                    <div className={styles.menuAnchor}>
                      <button
                        ref={(el) => {
                          updateBtnRefs.current[row.member_id] = el;
                        }}
                        type="button"
                        data-testid={`mf-fr-update-${row.member_id}`}
                        data-clickable="true"
                        data-effect="open-update-menu"
                        aria-haspopup={
                          mfcLive && (row.routes.length > 1 || row.note === "wait_until") ? "menu" : undefined
                        }
                        aria-expanded={isMenuOpen ? true : undefined}
                        className={`${styles.btn} ${styles.btnOutline} ${styles.btnUpdate}`}
                        onClick={() => {
                          const directUpload =
                            !mfcLive ||
                            (row.routes.length === 1 &&
                              row.routes[0] === "upload_cas" &&
                              row.note !== "wait_until");
                          if (directUpload) {
                            onUpload(row.member_id);
                          } else {
                            setOpenMenuMemberId((prev) => (prev === row.member_id ? null : row.member_id));
                          }
                        }}
                      >
                        {mfcLive && <RefreshCw size={12} aria-hidden="true" />}
                        {FR.update}
                      </button>

                      {isMenuOpen && (
                        <UpdateMenu
                          row={row}
                          onUpload={(id) => {
                            setOpenMenuMemberId(null);
                            onUpload(id);
                          }}
                          onFetch={(id) => {
                            setOpenMenuMemberId(null);
                            onFetch(id);
                          }}
                          onClose={() => {
                            setOpenMenuMemberId(null);
                            updateBtnRefs.current[row.member_id]?.focus();
                          }}
                        />
                      )}
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        );
      })}

      <div data-testid="mf-fr-footnote" className={`${styles.xs} ${styles.mu} ${styles.footnote}`}>
        {showDownFootnote ? (
          <>
            {FR.footnoteDown}{" "}
            <button
              type="button"
              data-clickable="true"
              data-effect="why-mfc-limit"
              className={styles.lnkBtn}
              onClick={onManage}
            >
              {FR.whyLimit}
            </button>
          </>
        ) : showBothFootnote ? (
          FR.footnoteBoth
        ) : showMfcFootnote ? (
          FR.footnoteMfc
        ) : (
          <>
            {FR.footnoteDefault}{" "}
            <button
              type="button"
              data-clickable="true"
              data-effect="manage-reminders"
              className={styles.lnkBtn}
              onClick={onManage}
            >
              {FR.manage}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
