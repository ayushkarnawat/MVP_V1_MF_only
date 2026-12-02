import { Clock, FileText, Link2 } from "lucide-react";
import { folioHealthCopy as copy } from "./folioHealthCopy";
import type { AllFolio, HealthRow, HealthSource, Severity } from "./types";
import styles from "./folioHealth.module.css";

type HealthTableProps =
  | { rows: HealthRow[]; variant: "attention" | "contacts"; onFix: (row: HealthRow) => void; onWhy: (row: HealthRow) => void }
  | { rows: AllFolio[]; variant: "all"; onFix: (row: HealthRow) => void; onWhy: (row: HealthRow) => void };

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDate(iso: string | null, withYear = true): string {
  if (!iso) return "";
  const datePart = iso.slice(0, 10);
  const parts = datePart.split("-");
  if (parts.length !== 3) return iso;
  const monthIdx = Number(parts[1]) - 1;
  const day = Number(parts[2]);
  const month = MONTHS[monthIdx];
  if (!month || Number.isNaN(day)) return iso;
  return withYear ? `${day} ${month} ${parts[0]}` : `${day} ${month}`;
}

function avatarColor(memberId: string): string {
  let hash = 0;
  for (let i = 0; i < memberId.length; i += 1) {
    hash = (hash * 31 + memberId.charCodeAt(i)) % 7;
  }
  return String(hash + 1);
}

function severityTone(severity: Severity): string {
  if (severity === "high") return "neg";
  if (severity === "medium") return "warn";
  return "muted";
}

function folioSuffix(masked: string): string {
  return masked.replace(/•/g, "").slice(-4);
}

function SourceCell({ source, note }: { source: HealthSource; note: string }) {
  const isMfc = source.kind === "mfcentral";
  const label = isMfc ? copy.mfCentral : source.detail === "summary" ? copy.casSummary : copy.casDetailed;
  return (
    <td data-testid="mf-fh-source">
      <span className={styles.sourceChip} data-source={source.kind}>
        {isMfc ? <Link2 size={11} aria-hidden="true" /> : <FileText size={11} aria-hidden="true" />}
        {label}
      </span>
      {note && <div className={styles.sourceDate}>{note}</div>}
    </td>
  );
}

export function HealthTable({ rows, variant, onFix, onWhy }: HealthTableProps) {
  if (variant === "all") {
    return (
      <>
        <table data-testid="mf-fh-table" className={styles.table}>
          <thead>
            <tr>
              {copy.allHeads.map((head, idx) => (
                <th key={head} scope="col" className={idx === 0 ? styles.whoCol : undefined}>
                  {head}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(row => {
              const nomineeNames = row.nominee.names.map(item => `${item.name} (${item.share}%)`).join(", ");
              const statusTone = row.nominee.state === "set" ? "pos" : row.nominee.state === "none" ? "neg" : "muted";
              const statusLabel =
                row.nominee.state === "set"
                  ? copy.chips.nomineeSet
                  : row.nominee.state === "none"
                    ? copy.chips.nomineeMissing
                    : row.nominee.state === "from_date"
                      ? copy.fromDate(formatDate(row.source.as_of, false))
                      : copy.chips.nomineeUnknown;
              const note = row.last_seen_note ?? formatDate(row.source.as_of, false);
              return (
                <tr key={row.folio_id} data-testid="mf-fh-row">
                  <td>
                    <span className={styles.av} data-color={avatarColor(row.member_id)} aria-label={row.member_name} title={row.member_name}>
                      {row.initial}
                    </span>
                  </td>
                  <td>
                    <b>{row.fund_name} · {row.folio_masked}</b>
                  </td>
                  <td>
                    {nomineeNames ? (
                      <span className={styles.sm}>{nomineeNames}</span>
                    ) : (
                      <span className={styles.mutedSm}>{copy.none}</span>
                    )}
                  </td>
                  <td>
                    <span data-testid="mf-fh-chip" data-tone={statusTone} className={styles.chip}>
                      {statusLabel}
                    </span>
                  </td>
                  <td className={styles.bd}>{row.kyc}</td>
                  <SourceCell source={row.source} note={note} />
                </tr>
              );
            })}
          </tbody>
        </table>
        <div className={styles.nomineeFooter}>{copy.nomineeFooter}</div>
      </>
    );
  }

  if (variant === "contacts") {
    return (
      <table data-testid="mf-fh-table" className={styles.table}>
        <thead>
          <tr>
            {copy.contactHeads.map((head, idx) => (
              <th key={head} scope="col" className={idx === 0 ? styles.whoCol : undefined}>
                {head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.id} data-testid="mf-fh-row">
              <td>
                <span className={styles.av} data-color={avatarColor(row.member_id)} aria-label={row.member_name} title={row.member_name}>
                  {row.initial}
                </span>
              </td>
              <td>
                <b>{row.fund_name} · {row.folio_masked}</b>
              </td>
              <td>
                {row.check === "contact_differs" ? (
                  <span className={styles.wrnB6}>{row.detail}</span>
                ) : (
                  <>
                    {row.detail}
                    {row.source.kind === "cas" && row.detail && (
                      <> <span className={styles.xsMu}>{copy.requestEmail}</span></>
                    )}
                  </>
                )}
              </td>
              <td>
                {row.detail_secondary === copy.notInCas ? (
                  <span className={styles.mu}>{row.detail_secondary}</span>
                ) : (
                  row.detail_secondary
                )}
              </td>
              <SourceCell source={row.source} note={formatDate(row.source.as_of, false)} />
            </tr>
          ))}
        </tbody>
      </table>
    );
  }

  return (
    <table data-testid="mf-fh-table" className={styles.table}>
      <thead>
        <tr>
          {copy.attentionHeads.map((head, idx) => (
            <th key={head || "actions"} scope="col" className={idx === 0 ? styles.whoCol : undefined}>
              {head}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map(row => {
          const isUnknown = row.check === "nominee_unknown" || row.check === "kyc_unknown" || row.check === "mobile_unknown";
          const showDetailUnderFund =
            Boolean(row.detail) &&
            row.check !== "missing_from_statement" &&
            !isUnknown;
          const sourceNote =
            row.check === "missing_from_statement" && row.detail
              ? row.detail
              : formatDate(row.source.as_of, true);

          return (
            <tr key={row.id} data-testid="mf-fh-row">
              <td>
                <span className={styles.av} data-color={avatarColor(row.member_id)} aria-label={row.member_name} title={row.member_name}>
                  {row.initial}
                </span>
              </td>
              <td>
                <b>{row.fund_house} · {row.fund_name}</b>
                {showDetailUnderFund && <div className={styles.detailLine}>{row.detail}</div>}
              </td>
              <td className={styles.mono}>{row.folio_masked}</td>
              <td>
                <span data-testid="mf-fh-chip" data-tone={severityTone(row.severity)} className={styles.chip}>
                  {row.label}
                </span>
              </td>
              <SourceCell source={row.source} note={sourceNote} />
              <td className={styles.r}>
                {row.fix?.state === "submitted" ? (
                  <span className={styles.requestChip}>
                    <Clock size={11} aria-hidden="true" />
                    {copy.requestSent(formatDate(row.fix.marked_at, false))}
                  </span>
                ) : isUnknown ? (
                  <button
                    type="button"
                    data-testid="mf-fh-why"
                    data-clickable
                    data-effect="open-why"
                    className={styles.btnQuiet}
                    onClick={() => onWhy(row)}
                  >
                    {copy.why}
                  </button>
                ) : (
                  <button
                    type="button"
                    data-testid={`mf-fh-fix-${row.id}`}
                    data-clickable
                    data-effect="open-fix-drawer"
                    aria-label={copy.fixAria(row.label, row.fund_name, folioSuffix(row.folio_masked))}
                    className={styles.btnOutlineSm}
                    onClick={() => onFix(row)}
                  >
                    {copy.howToFix}
                  </button>
                )}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
