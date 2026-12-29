import { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg } from "../Icons";
import type { Job, Lang, Paper } from "../types";
import { FieldsCard } from "./FieldsCard";
import { PaperTile } from "./PaperTile";
import { SafePassword } from "./SafePassword";
import { useJobActions } from "./useJobActions";

export interface DrawerProps {
  job: Job;
  language?: Lang;
  staticMode?: boolean;
  readOnDevice?: boolean;
  onUpdate?: (job: Job) => void;
  onDone?: (job: Job) => void;
  onUndone?: (job: Job) => void;
  onClose: () => void;
}

const BIN_DEFS: { key: string; area: string; copyKey: "binPortfolio" | "binVault" | "binGoldProperty" | "binOneQuestion" | "binLeftOut"; places: Paper["place"][] }[] = [
  { key: "port", area: "port", copyKey: "binPortfolio", places: ["portfolio"] },
  { key: "vault", area: "vault", copyKey: "binVault", places: ["vault"] },
  { key: "prop", area: "prop", copyKey: "binGoldProperty", places: ["gold", "property"] },
  { key: "ask", area: "ask", copyKey: "binOneQuestion", places: ["question"] },
  { key: "out", area: "out", copyKey: "binLeftOut", places: ["left_out"] },
];

export function Drawer({
  job,
  language = "en",
  staticMode = false,
  readOnDevice = false,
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
  const [editingFieldKey, setEditingFieldKey] = useState<string | null>(null);

  const {
    busy,
    error,
    passwordError,
    handleFieldChange,
    handleChoice,
    handlePasswordSubmit,
    handleConfirm,
    handleUndo,
    handleCancel,
  } = useJobActions({ job, language, onUpdate, onDone, onUndone });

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
  const readyCount = job.papers.filter(p => p.place !== "left_out").length;
  const isTerminalNoYes = job.status === "failed" || job.status === "expired" || job.status === "undone";

  const handleStart = () => {
    setStarted(true);
    setSortedCount(0);
  };

  const handleUndoAll = async () => {
    if (busy) return;
    if (job.status === "done") {
      await handleUndo();
    } else {
      await handleCancel();
      setStarted(false);
      setSortedCount(0);
    }
  };

  const currentPaper =
    started && sortedCount > 0 && sortedCount <= job.papers.length
      ? job.papers[sortedCount - 1]
      : null;

  const terminalFallback =
    job.status === "expired"
      ? copy.jobExpiredText
      : job.status === "undone"
        ? copy.undone
        : copy.streamFailedText;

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
        {readOnDevice && <p className="mira-sm">{copy.readOnDevice}</p>}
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
              <p>{job.toast ?? copy.papersSavedInPlaces.replace("{n}", String(readyCount))}</p>
            </>
          ) : isTerminalNoYes ? (
            <p>{job.toast ?? terminalFallback}</p>
          ) : job.needs && job.needs.kind !== "password" ? (
            <>
              <p>{job.needs.text}</p>
              {job.needs.options && (
                <div className="mira-bt">
                  {job.needs.options.map(opt => (
                    <button
                      key={opt.key}
                      type="button"
                      disabled={busy}
                      onClick={() => void handleChoice(opt.key)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              )}
            </>
          ) : job.status === "ready" && !job.needs ? (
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
          ) : job.status === "reading" ? (
            <p>{copy.loading}</p>
          ) : null}
        </div>
        {job.fields.length > 0 && (
          <FieldsCard
            fields={job.fields}
            language={language}
            staticMode={staticMode}
            busy={busy}
            editingKey={editingFieldKey}
            onEditingKeyChange={setEditingFieldKey}
            onChange={handleFieldChange}
          />
        )}
        {!staticMode && job.needs?.kind === "password" && (
          <SafePassword
            prompt={job.needs.text}
            language={language}
            busy={busy}
            error={passwordError}
            onSubmit={handlePasswordSubmit}
            onCancel={handleCancel}
          />
        )}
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
            hidden={!allSorted || isTerminalNoYes || job.status === "reading"}
            disabled={busy}
            onClick={() => void handleUndoAll()}
          >
            {copy.undoEverything}
          </button>
        </div>
        <div id="mira-bins">
          {started &&
            BIN_DEFS.filter(b => b.key !== "ask" || sortedPapers.some(p => p.place === "question")).map(
              b => {
                const items = sortedPapers.filter(p => b.places.includes(p.place));
                return (
                  <div
                    key={b.key}
                    className={items.length > 0 ? "mira-bin mira-f" : "mira-bin"}
                    data-b={b.key}
                    style={{ gridArea: b.area }}
                  >
                    <h4>{copy[b.copyKey]}</h4>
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
            <Dialog.Content
              asChild
              onEscapeKeyDown={e => {
                if (editingFieldKey !== null) {
                  e.preventDefault();
                  setEditingFieldKey(null);
                }
              }}
            >
              {content}
            </Dialog.Content>
          </div>
        </div>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
