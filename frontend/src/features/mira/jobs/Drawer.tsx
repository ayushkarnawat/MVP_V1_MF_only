import { useEffect, useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { ApiError } from "../../../lib/apiClient";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg } from "../Icons";
import { cancelJob, confirmJob, getJob, patchJob, undoJob } from "../jobsApi";
import type { Job, Lang, Paper } from "../types";
import { PaperTile } from "./PaperTile";

export interface DrawerProps {
  job: Job;
  language?: Lang;
  staticMode?: boolean;
  onUpdate?: (job: Job) => void;
  onDone?: (job: Job) => void;
  onUndone?: (job: Job) => void;
  onClose: () => void;
}

const BINS: { key: string; area: string; title: string; places: Paper["place"][] }[] = [
  { key: "port", area: "port", title: "Portfolio", places: ["portfolio"] },
  { key: "vault", area: "vault", title: "Vault", places: ["vault"] },
  { key: "prop", area: "prop", title: "Gold and property", places: ["gold", "property"] },
  { key: "ask", area: "ask", title: "One question", places: ["question"] },
  { key: "out", area: "out", title: "Left out", places: ["left_out"] },
];

export function Drawer({
  job,
  language = "en",
  staticMode = false,
  onUpdate,
  onDone,
  onUndone,
  onClose,
}: DrawerProps) {
  const copy = MIRA_COPY[language];
  const [sortedCount, setSortedCount] = useState(
    job.status === "reading" ? 0 : job.papers.length,
  );
  const [started, setStarted] = useState(job.status !== "reading");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const confirmingRef = useRef(false);
  const connectionLostRef = useRef(false);

  const reducedMotion =
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

  useEffect(() => {
    if (staticMode || !started) return;
    if (sortedCount >= job.papers.length) return;
    const delay = reducedMotion ? 0 : 260;
    const timer = setTimeout(() => {
      setSortedCount(prev => Math.min(prev + 1, job.papers.length));
    }, delay);
    return () => clearTimeout(timer);
  }, [started, sortedCount, job.papers.length, staticMode, reducedMotion]);

  const remainingPile = started ? job.papers.slice(sortedCount) : job.papers;
  const sortedPapers = started ? job.papers.slice(0, sortedCount) : [];
  const allSorted = started && sortedCount >= job.papers.length;
  const hasQuestion = Boolean(job.needs);
  const readyCount = job.papers.filter(p => p.place !== "left_out").length;

  const handleStart = () => {
    setStarted(true);
    setSortedCount(0);
  };

  const handleChoosePerson = async (personKey: string) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await patchJob(job.id, {
        person: personKey,
        paper_id: job.needs?.paper_id,
      });
      onUpdate?.(updated);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async () => {
    if (busy || confirmingRef.current || hasQuestion) return;
    confirmingRef.current = true;
    setBusy(true);
    setError(null);
    try {
      if (connectionLostRef.current) {
        const latest = await getJob(job.id);
        connectionLostRef.current = false;
        if (latest.status === "done") {
          onUpdate?.(latest);
          onDone?.(latest);
          return;
        }
      }
      const updated = await confirmJob(job.id);
      onUpdate?.(updated);
      if (updated.status === "done") {
        onDone?.(updated);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        const payload = err.payload as { code?: string; message?: string } | null;
        if (payload?.code === "changed") {
          try {
            const refreshed = await getJob(job.id);
            onUpdate?.(refreshed);
          } catch {
            // keep existing
          }
          setError(copy.changedPreviewNotice);
        } else {
          setError(payload?.message ?? copy.streamFailedText);
        }
      } else {
        connectionLostRef.current = true;
        setError(copy.streamFailedText);
      }
    } finally {
      confirmingRef.current = false;
      setBusy(false);
    }
  };

  const handleUndoAll = async () => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      if (job.status === "done") {
        const updated = await undoJob(job.id);
        onUpdate?.(updated);
        onUndone?.(updated);
      } else {
        const updated = await cancelJob(job.id);
        onUpdate?.(updated);
        setStarted(false);
        setSortedCount(0);
      }
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      setBusy(false);
    }
  };

  const currentPaper =
    started && sortedCount > 0 && sortedCount <= job.papers.length
      ? job.papers[sortedCount - 1]
      : null;

  const content = (
    <section
      className="mira-ws mira-nw"
      aria-label={job.title || copy.emptyTheDrawer}
      aria-busy={busy}
    >
      <header>
        <MiraRingSvg />
        <div>
          <div className="mira-n">{job.title || copy.emptyTheDrawer}</div>
          <div className="mira-d">{copy.nothingSavedYet}</div>
        </div>
        <span className="mira-g"></span>
        <button
          className="mira-ib"
          type="button"
          data-shut=""
          aria-label={copy.receiptClose}
          onClick={onClose}
        >
          <CloseIcon />
        </button>
      </header>
      <div className="mira-wl">
        <h5>{copy.whatYouDropped}</h5>
        <div id="mira-pl">
          {remainingPile.map((p, i) => (
            <PaperTile key={p.id} paper={p} index={i} />
          ))}
        </div>
      </div>
      <div className="mira-wr">
        {error && (
          <div className="mira-miss" role="alert">
            {error}
          </div>
        )}
        <div className="mira-res" id="mira-dres" aria-live="polite">
          {!started ? (
            <p>{copy.stillInPile.replace("{n}", String(job.papers.length))}</p>
          ) : !allSorted && currentPaper ? (
            <p>
              {copy.readingPaper
                .replace("{i}", String(sortedCount))
                .replace("{n}", String(job.papers.length))
                .replace("{name}", currentPaper.name)}
            </p>
          ) : job.status === "done" ? (
            <>
              <div className="mira-big">{copy.drawerEmpty}</div>
              <p>{job.toast ?? `${readyCount} papers saved in their places.`}</p>
            </>
          ) : job.needs ? (
            <>
              <p>{job.needs.text}</p>
              {job.needs.options && (
                <div className="mira-bt">
                  {job.needs.options.map(opt => (
                    <button
                      key={opt.key}
                      type="button"
                      disabled={busy}
                      onClick={() => void handleChoosePerson(opt.key)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              )}
            </>
          ) : (
            <div className="mira-bt">
              <button
                type="button"
                className="mira-go"
                disabled={busy}
                onClick={() => void handleConfirm()}
              >
                {copy.yesSave}
              </button>
            </div>
          )}
        </div>
        <div className="mira-bt">
          <button
            type="button"
            className="mira-go"
            id="mira-dgo"
            hidden={started}
            onClick={handleStart}
          >
            {copy.giveAllToMira}
          </button>
          <button
            type="button"
            id="mira-dundo"
            hidden={!allSorted}
            disabled={busy}
            onClick={() => void handleUndoAll()}
          >
            {copy.undoEverything}
          </button>
        </div>
        <div id="mira-bins">
          {started &&
            BINS.filter(b => b.key !== "ask" || sortedPapers.some(p => p.place === "question")).map(
              b => {
                const items = sortedPapers.filter(p => b.places.includes(p.place));
                return (
                  <div
                    key={b.key}
                    className={items.length > 0 ? "mira-bin mira-f" : "mira-bin"}
                    data-b={b.key}
                    style={{ gridArea: b.area }}
                  >
                    <h4>{b.title}</h4>
                    {items.map(p => (
                      <PaperTile
                        key={p.id}
                        paper={p}
                        index={job.papers.indexOf(p)}
                        showNote
                      />
                    ))}
                  </div>
                );
              },
            )}
        </div>
      </div>
    </section>
  );

  if (staticMode) return content;

  return (
    <Dialog.Root
      open
      onOpenChange={open => {
        if (!open) onClose();
      }}
    >
      <Dialog.Portal>
        <div className="mira-shot mira-live mira-app">
          <div className="mira-stage" id="mira-lv-drawer">
            <Dialog.Overlay asChild>
              <div className="mira-dim" />
            </Dialog.Overlay>
            <Dialog.Content asChild>{content}</Dialog.Content>
          </div>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
