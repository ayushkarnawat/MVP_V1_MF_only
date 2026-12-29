import { useState } from "react";
import { ConsentWords, saidOr, useConsentTexts } from "./ConsentAsk";
import { MIRA_COPY } from "./copy";
import { putConsent } from "./miraApi";
import type { ConsentKey, Lang, MiraStatus } from "./types";

export interface ConsentViewProps {
  language?: Lang;
  userName: string;
  onAgreed: (status: MiraStatus) => void;
  onDecline: () => void;
  onShowToast?: (text: string) => void;
}

const ASKED_HERE: ConsentKey[] = ["mira", "mira_journal", "mira_vault"];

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
  // The yes is stored with the published text, so there is nothing to agree to before that text is here.
  const { texts, failed, reload } = useConsentTexts(language);
  const version = (key: ConsentKey) => texts?.find(t => t.key === key)?.version;
  const noText = failed || (texts !== null && !version("mira"));

  const handleAgree = async () => {
    if (busy || !version("mira")) return;
    setBusy(true);
    setError(null);
    let latest: MiraStatus;
    try {
      latest = await putConsent("mira", true, version("mira"));
    } catch (err) {
      setError(saidOr(err, copy.streamFailedText));
      setBusy(false);
      reload();   // a newer text may have been published while this one was read
      return;
    }

    if (journal) {
      try {
        latest = await putConsent("mira_journal", true, version("mira_journal"));
      } catch (err) {
        setJournal(false);
        const msg = saidOr(err, copy.streamFailedText);
        setError(msg);
        onShowToast?.(msg);
      }
    }

    if (vault) {
      try {
        latest = await putConsent("mira_vault", true, version("mira_vault"));
      } catch (err) {
        setVault(false);
        const msg = saidOr(err, copy.streamFailedText);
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
          disabled={busy || !version("mira")}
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
        <div style={{ marginTop: 12 }}>
          {ASKED_HERE.map(key => texts?.find(t => t.key === key)).map(text => text && <ConsentWords key={text.key} text={text} />)}
          {!texts && !failed && <p className="mira-sm">{copy.loading}</p>}
        </div>
      )}
      {noText && (
        <div className="mira-miss" role="alert" style={{ marginTop: 12 }}>
          {copy.streamFailedText}{" "}
          <button type="button" className="mira-pl" onClick={reload}>{copy.tryAgain}</button>
        </div>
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
