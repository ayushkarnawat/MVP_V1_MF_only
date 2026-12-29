import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "./copy";
import { getConsentTexts, putConsent } from "./miraApi";
import type { ConsentKey, ConsentText, Lang, MiraStatus } from "./types";

export function saidOr(err: unknown, fallback: string): string {
  return (err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined) || fallback;
}

/** The published consent texts, in the person's language. null while they load. */
export function useConsentTexts(language: Lang, wanted = true) {
  const [texts, setTexts] = useState<ConsentText[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [tries, setTries] = useState(0);
  useEffect(() => {
    if (!wanted) return;
    const controller = new AbortController();
    setTexts(null);
    setFailed(false);
    getConsentTexts(controller.signal)
      .then(found => { if (!controller.signal.aborted) setTexts(found); })
      .catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => controller.abort();
  }, [language, wanted, tries]);
  const reload = useCallback(() => setTries(n => n + 1), []);
  return { texts, failed, reload };
}

/** One permission, word for word as published. Nothing here is written by the front end. */
export function ConsentWords({ text }: { text: ConsentText }) {
  return (
    <div className="mira-consent">
      <b>{text.title}</b>
      {text.body.split("\n").filter(line => line.trim()).map((line, i) => <p key={i} className="mira-sm">{line}</p>)}
    </div>
  );
}

/** Asks for one permission: the whole text first, then yes or not now. */
export function ConsentAsk({ consentKey, language = "en", onAgreed, onDecline }: {
  consentKey: ConsentKey;
  language?: Lang;
  onAgreed: (status: MiraStatus) => void;
  onDecline: () => void;
}) {
  const copy = MIRA_COPY[language];
  const { texts, failed, reload } = useConsentTexts(language);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const text = texts?.find(t => t.key === consentKey);
  const nothing = failed || (texts !== null && !text);

  const agree = async () => {
    if (busy || !text) return;
    setBusy(true);
    setError(null);
    try {
      onAgreed(await putConsent(consentKey, true, text.version));
    } catch (err) {
      setError(saidOr(err, copy.streamFailedText));
      if (err instanceof ApiError && (err.payload as { code?: string } | null)?.code === "changed") reload();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mira-sg" role="group" aria-label={text?.title ?? copy.loading}>
      {text ? <ConsentWords text={text} /> : <p className="mira-sm" role="status">{nothing ? copy.streamFailedText : copy.loading}</p>}
      {error && <div className="mira-miss" role="alert">{error}</div>}
      <div className="mira-lgb">
        {nothing
          ? <button type="button" className="mira-pl mira-s" onClick={reload}>{copy.tryAgain}</button>
          : <button type="button" className="mira-pl mira-s" disabled={busy || !text} onClick={() => void agree()}>{copy.consentAgreeOne}</button>}
        <button type="button" className="mira-pl" disabled={busy} onClick={onDecline}>{copy.consentNotNow}</button>
      </div>
    </div>
  );
}
