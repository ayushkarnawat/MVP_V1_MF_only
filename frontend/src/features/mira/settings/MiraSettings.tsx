import { useCallback, useContext, useEffect, useState } from "react";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import { ConsentAsk, saidOr, useConsentTexts } from "../ConsentAsk";
import { MIRA_COPY } from "../copy";
import { dayOf } from "../day";
import { useMira } from "../MiraProvider";
import {
  deleteAllThreads,
  deleteMemory,
  getMiraKept,
  listMemories,
  putConsent,
  setPreferences,
  type Memory,
} from "../miraApi";
import type { ConsentKey, MiraStatus } from "../types";
import { Memories } from "./Memories";
import { Reminders } from "./Reminders";
import { SavedChats } from "./SavedChats";

type Prefs = Parameters<typeof setPreferences>[0];

/** Everything shown here comes from the server's status, so a switch is on only when the server says so. */
export function MiraSettings() {
  const { status, takeStatus, onThreadDeleted } = useMira();
  const scope = useContext(ScopeContext);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [kept, setKept] = useState<{ consent: boolean; data: boolean } | null>(null);
  const [chatsVersion, setChatsVersion] = useState(0);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<"stop" | "delete_all" | "chats_off" | null>(null);
  const [asking, setAsking] = useState<ConsentKey | null>(null);

  const language = status?.language ?? "en";
  const copy = MIRA_COPY[language];
  const miraOn = Boolean(status?.consent.mira);
  const { texts } = useConsentTexts(language, Boolean(status?.enabled));

  useEffect(() => {
    if (status?.enabled) {
      setKept(null);
      return;
    }
    const controller = new AbortController();
    getMiraKept(controller.signal)
      .then(res => { if (!controller.signal.aborted) setKept(res); })
      .catch(() => {});
    return () => controller.abort();
  }, [status?.enabled]);

  useEffect(() => {
    if (!miraOn) {
      setMemories([]);
      return;
    }
    const controller = new AbortController();
    listMemories(controller.signal)
      .then(items => { if (!controller.signal.aborted) setMemories(items); })
      .catch(() => {});
    return () => controller.abort();
  }, [miraOn]);

  const handleSaved = useCallback((msg: string) => {
    setError(null);
    setMessage(msg);
  }, []);
  const handleError = useCallback((msg: string) => {
    setMessage(null);
    setError(msg);
  }, []);

  if (!status?.enabled) {
    if (!kept || (!kept.consent && !kept.data)) return null;
    const offConfirmWords = confirmAction && {
      stop: { title: copy.stopConfirmTitle, body: copy.stopConfirmBody, yes: copy.stopConfirmButton },
      delete_all: { title: copy.deleteAllConfirmTitle, body: copy.deleteAllConfirmBody, yes: copy.yesDelete },
      chats_off: { title: copy.savedChatsTitle, body: copy.savedChatsOffNote, yes: copy.yesDelete },
    }[confirmAction];
    const runOff = async (key: string, work: () => Promise<void>) => {
      if (busyKey) return;
      setBusyKey(key);
      setError(null);
      setMessage(null);
      try {
        await work();
        setConfirmAction(null);
        setMessage(copy.saved);
      } catch (err) {
        setError(saidOr(err, copy.streamFailedText));
      } finally {
        setBusyKey(null);
      }
    };
    const confirmOff = () => {
      if (confirmAction === "stop") {
        return runOff("stop", async () => {
          await putConsent("mira", false);
          if (typeof window !== "undefined" && "caches" in window) {
            void window.caches.delete("mira-share").catch(() => {});
            void window.caches.delete("mira-share-meta").catch(() => {});
          }
          if (typeof navigator !== "undefined" && "serviceWorker" in navigator) {
            void navigator.serviceWorker.getRegistrations?.().then(regs => {
              for (const r of regs) {
                if (r.active?.scriptURL.includes("mira-share-sw.js") || r.installing?.scriptURL.includes("mira-share-sw.js") || r.waiting?.scriptURL.includes("mira-share-sw.js")) {
                  void r.unregister();
                }
              }
            }).catch(() => {});
          }
          setKept({ consent: false, data: false });
        });
      }
      return runOff("delete_all", async () => {
        await deleteAllThreads();
        for (const memory of await listMemories()) await deleteMemory(memory.id);
        onThreadDeleted?.("all");
        setKept(prev => (prev ? { ...prev, data: false } : null));
      });
    };
    return (
      <div className="mira-shot mira-app">
        <div className="mira-stage">
          <div className="mira-acard mira-nw" style={{ position: "static", width: "100%" }}>
            <h4>{copy.name}</h4>
            {message && <p className="mira-sm" role="status" style={{ marginTop: 8 }}>{message}</p>}
            {error && <div className="mira-miss" role="alert" style={{ marginTop: 8 }}>{error}</div>}
            {offConfirmWords && (
              <div className="mira-miss" role="dialog" aria-label={offConfirmWords.title} style={{ marginTop: 12 }}>
                <b>{offConfirmWords.title}</b>
                <p style={{ margin: "4px 0 10px" }}>{offConfirmWords.body}</p>
                <div className="mira-foot" style={{ marginTop: 0 }}>
                  <button type="button" className="mira-pl mira-s" disabled={busyKey !== null} onClick={() => void confirmOff()}>
                    {offConfirmWords.yes}
                  </button>
                  <button type="button" className="mira-pl" disabled={busyKey !== null} onClick={() => setConfirmAction(null)}>
                    {copy.cancel}
                  </button>
                </div>
              </div>
            )}
            <div className="mira-foot" style={{ marginTop: 12 }}>
              {kept.data && (
                <button className="mira-pl" type="button" disabled={busyKey !== null} onClick={() => setConfirmAction("delete_all")}>
                  {copy.deleteEverything}
                </button>
              )}
              {kept.consent && (
                <button className="mira-pl" type="button" disabled={busyKey !== null} onClick={() => setConfirmAction("stop")}>
                  {copy.stopUsingMira}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  const run = async (key: string, work: () => Promise<MiraStatus | void>) => {
    if (busyKey) return;
    setBusyKey(key);
    setError(null);
    setMessage(null);
    try {
      const next = await work();
      if (next) takeStatus?.(next);
      setConfirmAction(null);
      setMessage(copy.saved);
    } catch (err) {
      setError(saidOr(err, copy.streamFailedText));
    } finally {
      setBusyKey(null);
    }
  };

  const savePrefs = (key: string, body: Prefs) => run(key, () => setPreferences(body));

  const toggleConsent = (key: ConsentKey) => {
    setMessage(null);
    if (!status.consent[key]) setAsking(key);   // the published text first, then the yes
    else if (key === "mira") setConfirmAction("stop");
    else void run(key, () => putConsent(key, false));
  };

  const confirmed = () => {
    if (confirmAction === "stop") return run("stop", () => putConsent("mira", false));
    if (confirmAction === "chats_off") return run("chats_off", () => setPreferences({ saved_chats_days: 0 }));
    return run("delete_all", async () => {
      await deleteAllThreads();
      setChatsVersion(v => v + 1);
      // Read again: the list on the screen may be old, or may never have loaded.
      for (const memory of await listMemories()) await deleteMemory(memory.id);
      setMemories([]);
      onThreadDeleted?.("all");
    });
  };

  const confirmWords = confirmAction && {
    stop: { title: copy.stopConfirmTitle, body: copy.stopConfirmBody, yes: copy.stopConfirmButton },
    delete_all: { title: copy.deleteAllConfirmTitle, body: copy.deleteAllConfirmBody, yes: copy.yesDelete },
    chats_off: { title: copy.savedChatsTitle, body: copy.savedChatsOffNote, yes: copy.yesDelete },
  }[confirmAction];

  const otherAdults = (scope?.members ?? []).filter(m => m.profile?.relationship !== "self" && m.profile?.relationship !== "child");   // the same rule as the server
  // Voice, pictures and training have no row of their own in the design. Their published title is the label.
  const extra = (texts ?? []).filter(t => {
    if (t.key === "mira_training") return miraOn;
    if (t.key === "mira_voice" || t.key === "mira_pictures") return Boolean(status.consent[t.key]) || status.offer.includes(t.key);
    return false;
  });

  const consentRow = (key: ConsentKey, label: string, sub: string) => {
    const on = Boolean(status.consent[key]);
    return (
      <div className="mira-rw" key={key}>
        <span>
          {label}
          <small>{sub}</small>
        </span>
        <button
          type="button"
          role="switch"
          aria-checked={on}
          aria-label={label}
          className={`mira-tg${on ? " mira-on" : ""}`}
          style={{ border: 0, padding: 0 }}
          disabled={busyKey !== null || (key !== "mira" && !miraOn)}
          onClick={() => toggleConsent(key)}
        />
      </div>
    );
  };
  const agreedOn = (key: ConsentKey) =>
    status.consent[key] ? copy.settingsPortfolioAgreed.replace("{date}", dayOf(status.consent[key], language)) : copy.settingsPortfolioNotAgreed;

  return (
    <div className="mira-shot mira-app">
      <div className="mira-stage">
        <div className="mira-acard mira-nw" style={{ position: "static", width: "100%" }}>
          <h4>{copy.name}</h4>
          <p>{copy.settingsIntro}</p>
          {message && <p className="mira-sm" role="status" style={{ marginTop: 8 }}>{message}</p>}
          {error && <div className="mira-miss" role="alert" style={{ marginTop: 8 }}>{error}</div>}
          {asking && (
            <ConsentAsk
              key={asking}
              consentKey={asking}
              language={language}
              onAgreed={next => { setAsking(null); takeStatus?.(next); handleSaved(copy.saved); }}
              onDecline={() => setAsking(null)}
            />
          )}
          {confirmWords && (
            <div className="mira-miss" role="dialog" aria-label={confirmWords.title} style={{ marginTop: 12 }}>
              <b>{confirmWords.title}</b>
              <p style={{ margin: "4px 0 10px" }}>{confirmWords.body}</p>
              <div className="mira-foot" style={{ marginTop: 0 }}>
                <button type="button" className="mira-pl mira-s" disabled={busyKey !== null} onClick={() => void confirmed()}>
                  {confirmWords.yes}
                </button>
                <button type="button" className="mira-pl" disabled={busyKey !== null} onClick={() => setConfirmAction(null)}>
                  {copy.cancel}
                </button>
              </div>
            </div>
          )}
          <div className="mira-two">
            <div>
              <h5>{copy.miraMayRead}</h5>
              {consentRow("mira", copy.yourPortfolio, agreedOn("mira"))}
              {consentRow("mira_journal", copy.yourJournal, copy.settingsJournalSub)}
              {consentRow("mira_vault", copy.yourVault, copy.settingsVaultSub)}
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
              {extra.map(t => consentRow(t.key, t.title, agreedOn(t.key)))}
            </div>
            {miraOn && (
              <div>
                <h5>{copy.miraMayRemember}</h5>
                <SavedChats
                  key={chatsVersion}
                  language={language}
                  enabled={status.saved_chats_days !== null}
                  retentionDays={status.saved_chats_days ?? 90}
                  busy={busyKey !== null}
                  onToggle={next => { if (next) void savePrefs("save_chats", { saved_chats_days: 90 }); else setConfirmAction("chats_off"); }}
                  onChangeRetention={days => void savePrefs("retention", { saved_chats_days: days })}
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
                    aria-checked={status.remember_facts}
                    aria-label={copy.rememberFacts}
                    className={`mira-tg${status.remember_facts ? " mira-on" : ""}`}
                    style={{ border: 0, padding: 0 }}
                    disabled={busyKey !== null}
                    onClick={() => void savePrefs("remember_facts", { remember_facts: !status.remember_facts })}
                  />
                </div>
                <Memories language={language} memories={memories} onChanged={setMemories} onError={handleError} onSaved={handleSaved} />
                <Reminders language={language} onError={handleError} onSaved={handleSaved} />
                <div className="mira-foot" style={{ marginTop: 16 }}>
                  <button className="mira-pl" type="button" disabled={busyKey !== null} onClick={() => setConfirmAction("delete_all")}>
                    {copy.deleteEverything}
                  </button>
                  <button className="mira-pl" type="button" disabled={busyKey !== null} onClick={() => setConfirmAction("stop")}>
                    {copy.stopUsingMira}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
