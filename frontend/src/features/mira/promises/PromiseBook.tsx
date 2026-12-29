import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { ApiError } from "@/lib/apiClient";
import { getVaultDocumentFile } from "@/features/mutual-funds/vault/vaultApi";
import NotFoundPage from "@/shell/layout/NotFoundPage";
import { paths } from "@/shell/nav/paths";
import { MIRA_COPY } from "../copy";
import { DraftCard } from "../DraftCard";
import { saidOr } from "../ConsentAsk";
import { deletePromise, listPromises, type MiraPromise } from "../miraApi";
import { useMira } from "../MiraProvider";
import { SureButton } from "../SureButton";
import type { Lang } from "../types";
import { forgetSavedPromises } from "./savePromiseOnce";

export interface PromiseBookStaticData {
  listTitle: string;
  toldLine?: string;
  clock?: { bold: string; text: string };
  promises: MiraPromise[];
  selectedId?: string;
}

export interface PromiseBookProps {
  staticData?: PromiseBookStaticData;
  staticMode?: boolean;
  language?: Lang;
}

function promiseTitle(p: MiraPromise): string {
  return p.person ? `${p.about}, ${p.person}` : p.about;
}

function daysUntil(dateStr: string): number | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(dateStr);
  const now = new Date();
  const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  let targetStart: number;
  if (m) {
    targetStart = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])).getTime();
  } else {
    const target = new Date(dateStr);
    if (Number.isNaN(target.getTime())) return null;
    targetStart = new Date(target.getFullYear(), target.getMonth(), target.getDate()).getTime();
  }
  const diffDays = Math.round((targetStart - todayStart) / 86_400_000);
  return diffDays < 0 ? null : diffDays;
}

function formatDate(dateStr: string, lang: Lang): string {
  const d = new Date(dateStr);
  if (Number.isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString(lang === "hi" ? "hi-IN" : "en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function buildDraftText(p: MiraPromise, copy: (typeof MIRA_COPY)["en"]): string {
  const lines = [
    copy.promiseDraftSubject.replace("{about}", p.about),
    "",
    copy.promiseDraftTold.replace("{promised}", p.promised),
  ];
  if (p.found) {
    lines.push(
      p.document
        ? copy.promiseDraftFoundPage.replace("{page}", String(p.document.page)).replace("{found}", p.found)
        : copy.promiseDraftFound.replace("{found}", p.found),
    );
  }
  lines.push("", copy.promiseDraftClosing);
  return lines.join("\n");
}

export function PromiseBook({ staticData, staticMode = false, language: propLang }: PromiseBookProps) {
  const { status, off, openMira, activeSheet, promisesVersion, statusFailed, retryStatus } = useMira();
  const navigate = useNavigate();
  const lang: Lang = propLang ?? status?.language ?? "en";
  const copy = MIRA_COPY[lang];

  const [promises, setPromises] = useState<MiraPromise[]>(() => staticData?.promises ?? []);
  const [selectedId, setSelectedId] = useState<string | null>(() => staticData?.selectedId ?? staticData?.promises[0]?.id ?? null);
  const [loading, setLoading] = useState(!staticMode && !staticData);
  const [error, setError] = useState<string | null>(null);
  const [draftOpen, setDraftOpen] = useState(false);
  const [reloadCount, setReloadCount] = useState(0);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const prevSheetRef = useRef(activeSheet);
  const failedTextRef = useRef(copy.streamFailedText);
  failedTextRef.current = copy.streamFailedText;

  useEffect(() => {
    const prev = prevSheetRef.current;
    prevSheetRef.current = activeSheet;
    if (prev && !activeSheet && status?.enabled && !off) {
      setReloadCount(c => c + 1);
    }
  }, [activeSheet, status?.enabled, off]);

  useEffect(() => {
    if (staticMode || staticData) return;
    if (off || (status && !status.enabled)) {
      setLoading(false);
      return;
    }
    if (!status) {
      setLoading(!statusFailed);
      setError(statusFailed ? failedTextRef.current : null);
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    listPromises(controller.signal)
      .then(items => {
        if (controller.signal.aborted) return;
        setPromises(items);
        setSelectedId(prev => (prev && items.some(p => p.id === prev) ? prev : items[0]?.id ?? null));
        setLoading(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? failedTextRef.current);
        setLoading(false);
      });
    return () => controller.abort();
  }, [staticMode, staticData, status?.enabled, off, reloadCount, promisesVersion, statusFailed]);

  if (!staticMode && (off || (status && !status.enabled))) {
    return <NotFoundPage />;
  }

  const selected = promises.find(p => p.id === selectedId) ?? promises[0] ?? null;
  const listHeading = staticData?.listTitle
    ?? (promises.length === 1 ? copy.promiseOne : copy.promiseCount.replace("{n}", String(promises.length)));

  const statusMeta = (s: MiraPromise["status"]) => {
    if (s === "differs") return { cls: "mira-wrp", label: copy.promiseDiffers };
    if (s === "matches") return { cls: "mira-okp", label: copy.promiseMatches };
    return { cls: "mira-q", label: copy.promiseWaiting };
  };

  const remove = async (id: string) => {
    if (deleting) return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await deletePromise(id);
      forgetSavedPromises();
      setDraftOpen(false);
      setSelectedId(null);
      setPromises(prev => prev.filter(p => p.id !== id));
    } catch (err) {
      setDeleteError(saidOr(err, copy.streamFailedText));
    } finally {
      setDeleting(false);
    }
  };

  // The tab is opened before the file is fetched, or the browser would block it. A paper that needs a password or an owner opens in the Vault.
  const openPage = async (paper: { id: string; page: number }) => {
    const tab = window.open("", "_blank");
    try {
      const url = URL.createObjectURL(await getVaultDocumentFile(paper.id));
      if (!tab) throw new Error("blocked");
      tab.location.href = `${url}#page=${paper.page}`;
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch {
      tab?.close();
      void navigate(paths.mutualFunds.vault());
    }
  };

  const days = selected?.return_by ? daysUntil(selected.return_by) : null;

  const content = (
    <div className="mira-cov mira-nw mira-pgv">
      <h3>{copy.promiseBookTitle}</h3>
      <p className="mira-sm">{copy.promiseBookSubtitle}</p>

      {error && !loading && (
        <>
          <div className="mira-miss" role="alert" style={{ marginTop: 16 }}>{error}</div>
          <div className="mira-lgb">
            <button type="button" className="mira-pl mira-s" onClick={() => { if (status) setReloadCount(c => c + 1); else retryStatus?.(); }}>
              {copy.tryAgain}
            </button>
          </div>
        </>
      )}
      {loading && <p className="mira-sm" style={{ marginTop: 16 }}>{copy.loading}</p>}

      {!loading && !error && (
        <div className="mira-cols" style={{ marginTop: 20, gridTemplateColumns: "1.25fr 1fr" }}>
          <div className="mira-acard">
            <h4>{listHeading}</h4>
            {promises.length === 0 ? (
              <p>{copy.promiseEmpty}</p>
            ) : (
              promises.map(p => {
                const isSel = selected?.id === p.id;
                const badge = statusMeta(p.status);
                return (
                  <div
                    key={p.id}
                    className={isSel ? "mira-rw mira-sel" : "mira-rw"}
                    role={staticMode ? undefined : "button"}
                    tabIndex={staticMode ? undefined : 0}
                    onClick={staticMode ? undefined : () => { setSelectedId(p.id); setDraftOpen(false); setDeleteError(null); }}
                    onKeyDown={staticMode ? undefined : e => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedId(p.id);
                        setDraftOpen(false);
                      }
                    }}
                  >
                    <span>
                      <b>{promiseTitle(p)}</b>
                      <small>{`“${p.promised}”`}</small>
                    </span>
                    <span className={badge.cls}>{badge.label}</span>
                  </div>
                );
              })
            )}
          </div>

          {selected && (
            <div className="mira-acard">
              <h4>{promiseTitle(selected)}</h4>
              {staticData?.toldLine && <p>{staticData.toldLine}</p>}
              <div className="mira-vs">
                <div>
                  <small>{copy.promiseToldLabel}</small>
                  <b>{selected.promised}</b>
                </div>
                <div className={selected.status === "differs" ? "mira-df" : undefined}>
                  <small>
                    {selected.document
                      ? copy.promisePaperPageLabel.replace("{page}", String(selected.document.page))
                      : copy.promisePaperLabel}
                  </small>
                  <b>{selected.found ?? "—"}</b>
                </div>
              </div>
              {staticData?.clock && selected.return_by ? (
                <div className="mira-clock">
                  <b>{staticData.clock.bold}</b>
                  <span>{staticData.clock.text}</span>
                </div>
              ) : selected.return_by && days !== null ? (
                <div className="mira-clock">
                  <b>{days === 0 ? copy.promiseLastDay : days === 1 ? copy.promiseDayLeft : copy.promiseDaysLeft.replace("{n}", String(days))}</b>
                  <span>{copy.promiseReturnNote.replace("{date}", formatDate(selected.return_by, lang))}</span>
                </div>
              ) : null}
              <div className="mira-foot">
                <button
                  className="mira-pl mira-s"
                  type="button"
                  tabIndex={staticMode ? -1 : undefined}
                  onClick={staticMode ? undefined : () => setDraftOpen(true)}
                >
                  {copy.promiseDraftBtn}
                </button>
                {selected.document && (
                  <button
                    className="mira-pl"
                    type="button"
                    tabIndex={staticMode ? -1 : undefined}
                    onClick={staticMode ? undefined : () => { if (selected.document) void openPage(selected.document); }}
                  >
                    {copy.promiseOpenPageBtn.replace("{page}", String(selected.document.page))}
                  </button>
                )}
                {!staticMode && (
                  <SureButton
                    key={selected.id}
                    label={copy.memoryDelete}
                    question={copy.promiseDeleteSure}
                    language={lang}
                    disabled={deleting}
                    onSure={() => void remove(selected.id)}
                  />
                )}
              </div>
              {deleteError && <div className="mira-miss" role="alert">{deleteError}</div>}
              {!staticMode && draftOpen && (
                <DraftCard
                  title={copy.promiseDraftTitle}
                  text={buildDraftText(selected, copy)}
                  language={lang}
                  onClose={() => setDraftOpen(false)}
                />
              )}
            </div>
          )}
        </div>
      )}

      <div className="mira-acard mira-drop">
        <div>
          <h4>{copy.promiseDropTitle}</h4>
          <p>{copy.promiseDropSub}</p>
        </div>
        <button
          className="mira-pl mira-s"
          type="button"
          tabIndex={staticMode ? -1 : undefined}
          onClick={staticMode ? undefined : () => openMira({ sheet: "pitch" })}
        >
          {copy.promisePasteBtn}
        </button>
        {staticMode && (
          <>
            <button
              className="mira-pl"
              type="button"
              tabIndex={-1}
            >
              {copy.promiseAddFileBtn}
            </button>
            <button
              className="mira-pl"
              type="button"
              tabIndex={-1}
            >
              {copy.promiseSayItBtn}
            </button>
          </>
        )}
      </div>
    </div>
  );

  if (staticMode) return content;

  return (
    <div className="mira-shot mira-app">
      <div className="mira-stage">
        {content}
      </div>
    </div>
  );
}
