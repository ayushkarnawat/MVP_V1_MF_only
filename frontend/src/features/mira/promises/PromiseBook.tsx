import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { ApiError } from "@/lib/apiClient";
import NotFoundPage from "@/shell/layout/NotFoundPage";
import { paths } from "@/shell/nav/paths";
import { MIRA_COPY } from "../copy";
import { DraftCard } from "../DraftCard";
import { listPromises, type MiraPromise } from "../miraApi";
import { useMira } from "../MiraProvider";
import type { Lang } from "../types";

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
  const target = new Date(dateStr);
  if (Number.isNaN(target.getTime())) return null;
  return Math.max(0, Math.ceil((target.getTime() - Date.now()) / 86_400_000));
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

function buildDraftText(p: MiraPromise): string {
  const lines = [
    `Subject: Clarification on ${p.about}`,
    "",
    `I was told: "${p.promised}".`,
  ];
  if (p.found) {
    const pagePart = p.document ? ` (page ${p.document.page})` : "";
    lines.push(`The document${pagePart} states: "${p.found}".`);
  }
  lines.push("", "Please clarify in writing which terms apply.");
  return lines.join("\n");
}

export function PromiseBook({ staticData, staticMode = false, language: propLang }: PromiseBookProps) {
  const { status, openMira } = useMira();
  const navigate = useNavigate();
  const lang: Lang = propLang ?? status?.language ?? "en";
  const copy = MIRA_COPY[lang];

  const [promises, setPromises] = useState<MiraPromise[]>(() => staticData?.promises ?? []);
  const [selectedId, setSelectedId] = useState<string | null>(() => staticData?.selectedId ?? staticData?.promises[0]?.id ?? null);
  const [loading, setLoading] = useState(!staticMode && !staticData);
  const [error, setError] = useState<string | null>(null);
  const [draftOpen, setDraftOpen] = useState(false);

  useEffect(() => {
    if (staticMode || staticData) return;
    if (status && !status.enabled) {
      setLoading(false);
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
        setError(said ?? copy.streamFailedText);
        setLoading(false);
      });
    return () => controller.abort();
  }, [staticMode, staticData, status, copy.streamFailedText]);

  if (!staticMode && status && !status.enabled) {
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

  const days = selected?.return_by ? daysUntil(selected.return_by) : null;

  const content = (
    <div className="mira-cov mira-nw mira-pgv">
      <h3>{copy.promiseBookTitle}</h3>
      <p className="mira-sm">{copy.promiseBookSubtitle}</p>

      {error && <div className="mira-miss" role="alert" style={{ marginTop: 16 }}>{error}</div>}
      {loading && <p className="mira-sm" style={{ marginTop: 16 }}>{copy.loading}</p>}

      {!loading && (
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
                    onClick={staticMode ? undefined : () => { setSelectedId(p.id); setDraftOpen(false); }}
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
                  <b>{copy.promiseDaysLeft.replace("{n}", String(days))}</b>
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
                    onClick={staticMode ? undefined : () => void navigate(paths.mutualFunds.vault())}
                  >
                    {copy.promiseOpenPageBtn.replace("{page}", String(selected.document.page))}
                  </button>
                )}
              </div>
              {!staticMode && draftOpen && (
                <DraftCard
                  title={copy.promiseDraftTitle}
                  text={buildDraftText(selected)}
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
        <button
          className="mira-pl"
          type="button"
          tabIndex={staticMode ? -1 : undefined}
          onClick={staticMode ? undefined : () => openMira({ sheet: "pitch", id: "photo" })}
        >
          {copy.promiseAddFileBtn}
        </button>
        <button
          className="mira-pl"
          type="button"
          tabIndex={staticMode ? -1 : undefined}
          onClick={staticMode ? undefined : () => openMira({ sheet: "pitch", id: "voice" })}
        >
          {copy.promiseSayItBtn}
        </button>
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
