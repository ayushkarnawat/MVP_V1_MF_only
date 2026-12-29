import { useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "./copy";
import { putConsent } from "./miraApi";
import type { Lang, MiraStatus } from "./types";

export interface ConsentViewProps {
  language?: Lang;
  userName: string;
  onAgreed: (status: MiraStatus) => void;
  onDecline: () => void;
  onShowToast?: (text: string) => void;
}

function errorMessage(err: unknown, fallback: string): string {
  if (err instanceof ApiError) {
    const msg = (err.payload as { message?: string } | null)?.message;
    if (msg) return msg;
  }
  return fallback;
}

export function ConsentView({
  language = "en",
  userName,
  onAgreed,
  onDecline,
  onShowToast,
}: ConsentViewProps) {
  const copy = MIRA_COPY[language];
  const [journal, setJournal] = useState(false);
  const [vault, setVault] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showNotice, setShowNotice] = useState(false);

  const handleAgree = async () => {
    if (busy) return;
    setBusy(true);
    setError(null);
    let latest: MiraStatus;
    try {
      latest = await putConsent("mira", true);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
      setBusy(false);
      return;
    }

    if (journal) {
      try {
        latest = await putConsent("mira_journal", true);
      } catch (err) {
        setJournal(false);
        const msg = errorMessage(err, copy.streamFailedText);
        setError(msg);
        onShowToast?.(msg);
      }
    }

    if (vault) {
      try {
        latest = await putConsent("mira_vault", true);
      } catch (err) {
        setVault(false);
        const msg = errorMessage(err, copy.streamFailedText);
        setError(msg);
        onShowToast?.(msg);
      }
    }

    setBusy(false);
    onAgreed(latest);
  };

  return (
    <>
      <div className="mira-hi">{copy.consentGreeting.replace("{name}", userName)}</div>
      <p style={{ margin: "0 0 16px", fontSize: 15 }}>{copy.consentIntro}</p>
      <div className="mira-acard" style={{ position: "static", marginBottom: 18 }}>
        <h5 style={{ marginBottom: 8 }}>{copy.miraMayRead}</h5>
        <div className="mira-rw">
          <span>
            {copy.yourPortfolio}
            <small>{copy.consentPortfolioSub}</small>
          </span>
          <span className="mira-q">{copy.consentNeededBadge}</span>
        </div>
        <div className="mira-rw">
          <span>
            {copy.yourJournal}
            <small>{copy.consentJournalSub}</small>
          </span>
          <button
            type="button"
            role="switch"
            aria-checked={journal}
            aria-label={copy.yourJournal}
            className={`mira-tg${journal ? " mira-on" : ""}`}
            style={{ border: 0, padding: 0 }}
            disabled={busy}
            onClick={() => setJournal(v => !v)}
          />
        </div>
        <div className="mira-rw">
          <span>
            {copy.yourVault}
            <small>{copy.consentVaultSub}</small>
          </span>
          <button
            type="button"
            role="switch"
            aria-checked={vault}
            aria-label={copy.yourVault}
            className={`mira-tg${vault ? " mira-on" : ""}`}
            style={{ border: 0, padding: 0 }}
            disabled={busy}
            onClick={() => setVault(v => !v)}
          />
        </div>
      </div>
      <div className="mira-foot">
        <span className="mira-chk">{copy.consentChk1}</span>
        <span className="mira-chk">{copy.consentChk2}</span>
        <span className="mira-chk">{copy.consentChk3}</span>
      </div>
      <div className="mira-foot" style={{ marginTop: 20 }}>
        <button
          className="mira-pl mira-s"
          type="button"
          disabled={busy}
          onClick={() => void handleAgree()}
        >
          {copy.consentAgree}
        </button>
        <button
          className="mira-pl"
          type="button"
          disabled={busy}
          onClick={onDecline}
        >
          {copy.consentNotNow}
        </button>
        <button
          className="mira-pl"
          type="button"
          aria-expanded={showNotice}
          onClick={() => setShowNotice(v => !v)}
        >
          {copy.consentReadNotice}
        </button>
      </div>
      {showNotice && (
        <p className="mira-sm" style={{ marginTop: 12 }}>
          {copy.consentFullNoticeText}
        </p>
      )}
      {error && (
        <div className="mira-miss" role="alert" style={{ marginTop: 12 }}>
          {error}
        </div>
      )}
      <p className="mira-sm" style={{ marginTop: 16 }}>
        {copy.consentVoicePicNote}
      </p>
    </>
  );
}
