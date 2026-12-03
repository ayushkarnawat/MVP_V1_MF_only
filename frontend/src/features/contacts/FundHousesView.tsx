import { useCallback, useEffect, useMemo, useState } from "react";
import { Building2, Mail, Phone } from "lucide-react";
import { getFundHouses } from "./contactsApi";
import { contactsCopy } from "./contactsCopy";
import { maskPhone, telHref } from "./contactsLogic";
import type { EscalationStep } from "./contactsTypes";
import styles from "./fundHouses.module.css";

export interface FundHousesViewProps {
  memberId: string | null;
  highlightedAmc?: string | null;
}

function maskEmail(email: string | null | undefined): string {
  if (!email) return "";
  const at = email.indexOf("@");
  if (at <= 0) return "••••";
  const local = email.slice(0, at);
  const domain = email.slice(at + 1);
  return `${local.slice(0, Math.min(2, local.length))}••••@${domain}`;
}

function formatVerifiedDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" }).format(date);
}

export function FundHousesView({ memberId, highlightedAmc }: FundHousesViewProps) {
  const [entries, setEntries] = useState<EscalationStep[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(false);
    try {
      const data = await getFundHouses(memberId);
      setEntries(data);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [memberId]);

  useEffect(() => {
    void load();
  }, [load]);

  const verifiedEntries = useMemo(() => {
    const verified = entries.filter((entry): entry is EscalationStep & { verified_on: string } => Boolean(entry.verified_on));
    const amcs = verified.filter((entry) => entry.kind === "amc");
    const rtas = verified.filter((entry) => entry.kind !== "amc");
    return [...amcs, ...rtas];
  }, [entries]);

  if (loading) {
    return (
      <div role="status" className={styles.stateCard}>
        {contactsCopy.NEW_fundHousesLoading}
      </div>
    );
  }

  if (error) {
    return (
      <div role="alert" className={styles.errorCard}>
        <span>{contactsCopy.NEW_fundHousesError}</span>
        <button
          type="button"
          data-clickable=""
          data-effect="retry"
          onClick={() => void load()}
          className={styles.secondaryBtnSm}
        >
          {contactsCopy.NEW_fundHousesRetry}
        </button>
      </div>
    );
  }

  if (verifiedEntries.length === 0) {
    return (
      <section data-testid="mf-c-fund-houses" className={styles.emptyCard}>
        <span className={styles.emptyTile} aria-hidden="true">
          <Building2 size={26} />
        </span>
        <h2 className={styles.emptyTitle}>{contactsCopy.NEW_fundHousesEmptyTitle}</h2>
        <p className={styles.emptyBody}>{contactsCopy.NEW_fundHousesEmptyBody}</p>
      </section>
    );
  }

  const normalizedHighlight = highlightedAmc?.trim().toLowerCase() ?? "";

  return (
    <section data-testid="mf-c-fund-houses" className={styles.grid}>
      {verifiedEntries.map((entry) => {
        const isAmc = entry.kind === "amc";
        const isHighlighted = normalizedHighlight !== "" && entry.name.toLowerCase() === normalizedHighlight;
        const maskedPhone = maskPhone(entry.phone);
        const maskedEmail = maskEmail(entry.email);

        return (
          <article
            key={entry.entry_id ?? `${entry.kind}-${entry.name}`}
            data-testid="mf-c-fund-house"
            className={`${styles.card} ${isHighlighted ? styles.cardHighlighted : ""}`}
          >
            <div className={styles.cardTop}>
              <span className={`${styles.chip} ${styles.chipInfo}`}>
                {isAmc ? contactsCopy.NEW_fundHouseRole : contactsCopy.NEW_registrarRole}
              </span>
              <span className={`${styles.chip} ${styles.chipPos}`}>
                {contactsCopy.NEW_verifiedOn(formatVerifiedDate(entry.verified_on))}
              </span>
            </div>

            <h3 className={styles.cardName}>{entry.name}</h3>

            {maskedPhone && <div className={styles.maskedMeta}>{maskedPhone}</div>}
            {maskedEmail && <div className={styles.maskedMeta}>{maskedEmail}</div>}

            {(entry.phone || entry.email) && (
              <div className={styles.actionsRow}>
                {entry.phone && (
                  <a
                    href={telHref(entry.phone)}
                    aria-label={contactsCopy.NEW_fundHouseCallLabel(entry.name)}
                    title={contactsCopy.phoneTitle}
                    className={styles.iconBtn}
                  >
                    <Phone size={16} aria-hidden="true" />
                  </a>
                )}
                {entry.email && (
                  <a
                    href={`mailto:${entry.email}`}
                    aria-label={contactsCopy.NEW_fundHouseEmailLabel(entry.name)}
                    title={contactsCopy.mailTitle}
                    className={styles.iconBtn}
                  >
                    <Mail size={16} aria-hidden="true" />
                  </a>
                )}
              </div>
            )}
          </article>
        );
      })}
    </section>
  );
}
