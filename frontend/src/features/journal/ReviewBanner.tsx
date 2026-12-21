import { useState } from "react";
import { Bell } from "lucide-react";
import { addFollowUp, snoozeReview } from "./api";
import { journalCopy as copy } from "./journalCopy";
import type { JournalNote } from "./types";
import styles from "./journal.module.css";

export interface ReviewBannerProps {
  note: JournalNote;
  onChange: (note: JournalNote) => void;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDate(iso: string | null): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  const month = MONTHS[Number(m) - 1] ?? "";
  return `${d} ${month} ${y}`;
}

function formatPct(raw: unknown): string {
  if (raw === null || raw === undefined) return "";
  const str = String(raw);
  const num = Number(str);
  if (Number.isNaN(num)) return str;
  const prefix = num > 0 && !str.startsWith("+") ? "+" : "";
  return `${prefix}${str}%`;
}

export function ReviewBanner({ note, onChange }: ReviewBannerProps) {
  const [busy, setBusy] = useState(false);

  const schemeLink = note.links.find((l) => l.kind === "scheme")?.label;
  // The fund's own link label first: chips can also hold family-member or event chips.
  const fundName = schemeLink ? schemeLink.replace(/^Fund:\s*/, "") : (note.chips?.[0] ?? "");
  const navPct = formatPct(note.snapshots?.nav_change_pct);
  const catPct = formatPct(note.snapshots?.category_change_pct);

  const handleFollowUp = async () => {
    setBusy(true);
    try {
      const updated = await addFollowUp(note.id);
      onChange(updated);
    } finally {
      setBusy(false);
    }
  };

  const handleSnooze = async () => {
    setBusy(true);
    try {
      const updated = await snoozeReview(note.id);
      onChange(updated);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={styles.reviewBanner} data-testid="mf-02-review-banner" role="region" aria-label={copy.reviewOn}>
      <Bell size={16} className={styles.reviewBannerIcon} aria-hidden="true" />
      <span className={styles.reviewBannerText}>
        <strong>{copy.reviewReached(formatDate(note.review_on))}</strong>{" "}
        {copy.reviewResult(fundName, navPct, catPct)}
      </span>
      <button
        type="button"
        className={styles.primaryBtn}
        data-testid="mf-02-review-follow-up"
        data-clickable=""
        data-effect="follow-up"
        disabled={busy}
        onClick={() => { void handleFollowUp(); }}
      >
        {copy.addFollowUp}
      </button>
      <button
        type="button"
        className={styles.ghostBtn}
        data-testid="mf-02-review-snooze"
        data-clickable=""
        data-effect="snooze"
        disabled={busy}
        onClick={() => { void handleSnooze(); }}
      >
        {copy.snooze}
      </button>
    </div>
  );
}
