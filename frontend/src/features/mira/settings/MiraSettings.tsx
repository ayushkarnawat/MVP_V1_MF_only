import { useCallback, useContext, useEffect, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import { useMira } from "../MiraProvider";
import { MIRA_COPY } from "../copy";
import {
  deleteAllThreads,
  deleteMemory,
  listMemories,
  putConsent,
  setPreferences,
  type Memory,
} from "../miraApi";
import type { ConsentKey, MiraStatus } from "../types";
import { Memories } from "./Memories";
import { Reminders } from "./Reminders";
import { SavedChats } from "./SavedChats";

function errorMessage(err: unknown, fallback: string): string {
  if (err instanceof ApiError) {
    const msg = (err.payload as { message?: string } | null)?.message;
    if (msg) return msg;
  }
  return fallback;
}

export function MiraSettings() {
  const { status: contextStatus } = useMira();
  const scope = useContext(ScopeContext);
  const [localStatus, setLocalStatus] = useState<MiraStatus | null>(contextStatus);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [saveChats, setSaveChats] = useState(false);
  const [retentionDays, setRetentionDays] = useState<30 | 90 | 365>(90);
  const [rememberFacts, setRememberFacts] = useState(true);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<"stop" | "delete_all" | null>(null);

  useEffect(() => {
    setLocalStatus(contextStatus);
  }, [contextStatus]);

  const status = localStatus ?? contextStatus;
  const language = status?.language ?? "en";
  const copy = MIRA_COPY[language];

  useEffect(() => {
    if (!status?.enabled) return;
    const controller = new AbortController();
    listMemories(controller.signal)
      .then(items => {
        if (!controller.signal.aborted) setMemories(items);
      })
      .catch(() => {});
    return () => controller.abort();
  }, [status?.enabled]);

  const handleSaved = useCallback((msg: string) => {
    setError(null);
    setMessage(msg);
  }, []);

  const handleError = useCallback((msg: string) => {
    setMessage(null);
    setError(msg);
  }, []);

  if (!status?.enabled) return null;

  const toggleConsent = async (key: ConsentKey, next: boolean) => {
    if (busyKey) return;
    if (key === "mira" && !next) {
      setConfirmAction("stop");
      return;
    }
    setBusyKey(key);
    setError(null);
    setMessage(null);
    try {
      const updated = await putConsent(key, next);
      setLocalStatus(updated);
      setMessage(copy.saved);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const confirmStopMira = async () => {
    if (busyKey) return;
    setBusyKey("mira");
    setError(null);
    setMessage(null);
    try {
      const updated = await putConsent("mira", false);
      setLocalStatus(updated);
      setMemories([]);
      setSaveChats(false);
      setConfirmAction(null);
      setMessage(copy.saved);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const confirmDeleteAll = async () => {
    if (busyKey) return;
    setBusyKey("delete_all");
    setError(null);
    setMessage(null);
    try {
      await Promise.all([
        deleteAllThreads(),
        ...memories.map(m => deleteMemory(m.id)),
      ]);
      setMemories([]);
      setConfirmAction(null);
      setMessage(copy.saved);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const handleToggleSaveChats = async (next: boolean) => {
    if (busyKey) return;
    setBusyKey("save_chats");
    setError(null);
    setMessage(null);
    try {
      const updated = await setPreferences({ save_chats: next } as Parameters<typeof setPreferences>[0]);
      setLocalStatus(updated);
      setSaveChats(next);
      setMessage(copy.saved);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const handleChangeRetention = async (days: 30 | 90 | 365) => {
    if (busyKey) return;
    setBusyKey("retention");
    setError(null);
    setMessage(null);
    try {
      const updated = await setPreferences({ chat_retention_days: days } as Parameters<typeof setPreferences>[0]);
      setLocalStatus(updated);
      setRetentionDays(days);
      setMessage(copy.saved);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const handleToggleRememberFacts = async () => {
    if (busyKey) return;
    const next = !rememberFacts;
    setBusyKey("remember_facts");
    setError(null);
    setMessage(null);
    try {
      const updated = await setPreferences({ remember_facts: next } as Parameters<typeof setPreferences>[0]);
      setLocalStatus(updated);
      setRememberFacts(next);
      setMessage(copy.saved);
    } catch (err) {
      setError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const miraOn = Boolean(status.consent.mira);
  const journalOn = Boolean(status.consent.mira_journal);
  const vaultOn = Boolean(status.consent.mira_vault);
  const otherAdults = (scope?.members ?? []).filter(m => m.profile?.relationship !== "self");

  return (
    <div className="mira-shot mira-app">
      <div className="mira-stage">
        <div className="mira-acard mira-nw" style={{ position: "static", width: "100%" }}>
          <h4>{copy.name}</h4>
          <p>{copy.settingsIntro}</p>
          {message && (
            <p className="mira-sm" role="status" style={{ marginTop: 8 }}>
              {message}
            </p>
          )}
          {error && (
            <div className="mira-miss" role="alert" style={{ marginTop: 8 }}>
              {error}
            </div>
          )}
          {confirmAction && (
            <div className="mira-miss" role="dialog" aria-label={confirmAction === "stop" ? copy.stopConfirmTitle : copy.deleteAllConfirmTitle} style={{ marginTop: 12 }}>
              <b>{confirmAction === "stop" ? copy.stopConfirmTitle : copy.deleteAllConfirmTitle}</b>
              <p style={{ margin: "4px 0 10px" }}>
                {confirmAction === "stop" ? copy.stopConfirmBody : copy.deleteAllConfirmBody}
              </p>
              <div className="mira-foot" style={{ marginTop: 0 }}>
                <button
                  type="button"
                  className="mira-pl mira-s"
                  disabled={busyKey !== null}
                  onClick={() => void (confirmAction === "stop" ? confirmStopMira() : confirmDeleteAll())}
                >
                  {confirmAction === "stop" ? copy.stopConfirmButton : copy.deleteEverything}
                </button>
                <button
                  type="button"
                  className="mira-pl"
                  disabled={busyKey !== null}
                  onClick={() => setConfirmAction(null)}
                >
                  {copy.cancel}
                </button>
              </div>
            </div>
          )}
          <div className="mira-two">
            <div>
              <h5>{copy.miraMayRead}</h5>
              <div className="mira-rw">
                <span>
                  {copy.yourPortfolio}
                  <small>
                    {status.consent.mira
                      ? copy.settingsPortfolioAgreed.replace("{date}", status.consent.mira)
                      : copy.settingsPortfolioNotAgreed}
                  </small>
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={miraOn}
                  aria-label={copy.yourPortfolio}
                  className={`mira-tg${miraOn ? " mira-on" : ""}`}
                  style={{ border: 0, padding: 0 }}
                  disabled={busyKey !== null}
                  onClick={() => void toggleConsent("mira", !miraOn)}
                />
              </div>
              <div className="mira-rw">
                <span>
                  {copy.yourJournal}
                  <small>{copy.settingsJournalSub}</small>
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={journalOn}
                  aria-label={copy.yourJournal}
                  className={`mira-tg${journalOn ? " mira-on" : ""}`}
                  style={{ border: 0, padding: 0 }}
                  disabled={busyKey !== null}
                  onClick={() => void toggleConsent("mira_journal", !journalOn)}
                />
              </div>
              <div className="mira-rw">
                <span>
                  {copy.yourVault}
                  <small>{copy.settingsVaultSub}</small>
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={vaultOn}
                  aria-label={copy.yourVault}
                  className={`mira-tg${vaultOn ? " mira-on" : ""}`}
                  style={{ border: 0, padding: 0 }}
                  disabled={busyKey !== null}
                  onClick={() => void toggleConsent("mira_vault", !vaultOn)}
                />
              </div>
              {otherAdults.length > 0 && (
                <div className="mira-rw">
                  <span>
                    {otherAdults.map(m => m.name).join(", ")}
                    <small>{copy.settingsAdultsSub}</small>
                  </span>
                  <span className="mira-q">{miraOn ? copy.settingsPortfolioAgreedPlain : copy.settingsBlocked}</span>
                </div>
              )}
              <div className="mira-rw">
                <span>
                  {copy.settingsChildrenLabel}
                  <small>{copy.settingsChildrenSub}</small>
                </span>
                <span className="mira-q">{copy.settingsBlocked}</span>
              </div>
            </div>
            <div>
              <h5>{copy.miraMayRemember}</h5>
              <SavedChats
                language={language}
                enabled={saveChats}
                retentionDays={retentionDays}
                busy={busyKey !== null}
                onToggle={handleToggleSaveChats}
                onChangeRetention={handleChangeRetention}
                onError={handleError}
                onSaved={handleSaved}
              />
              <div className="mira-rw">
                <span>
                  {copy.rememberFacts}
                  <small>{copy.rememberFactsSub}</small>
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={rememberFacts}
                  aria-label={copy.rememberFacts}
                  className={`mira-tg${rememberFacts ? " mira-on" : ""}`}
                  style={{ border: 0, padding: 0 }}
                  disabled={busyKey !== null}
                  onClick={() => void handleToggleRememberFacts()}
                />
              </div>
              <Memories
                language={language}
                memories={memories}
                onChanged={setMemories}
                onError={handleError}
                onSaved={handleSaved}
              />
              <Reminders
                language={language}
                onError={handleError}
                onSaved={handleSaved}
              />
              <div className="mira-foot" style={{ marginTop: 16 }}>
                <button
                  className="mira-pl"
                  type="button"
                  disabled={busyKey !== null}
                  onClick={() => setConfirmAction("delete_all")}
                >
                  {copy.deleteEverything}
                </button>
                <button
                  className="mira-pl"
                  type="button"
                  disabled={busyKey !== null}
                  onClick={() => setConfirmAction("stop")}
                >
                  {copy.stopUsingMira}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
