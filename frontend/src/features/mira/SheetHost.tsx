import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { paths } from "@/shell/nav/paths";
import { MIRA_COPY } from "./copy";
import { DraftCard } from "./DraftCard";
import { getReceipt, getSheet, saveReceiptPdf } from "./miraApi";
import { savePromiseOnce } from "./promises/savePromiseOnce";
import { ReceiptSheet } from "./ReceiptSheet";
import type { Do, Job, Lang, Receipt, Sheet, WideSheet } from "./types";
import { WideSheetView } from "./WideSheet";

const LazyDrawer = lazy(() => import("./jobs/Drawer").then(m => ({ default: m.Drawer })));
const LazyOrderCheck = lazy(() => import("./sheets/OrderCheck").then(m => ({ default: m.OrderCheck })));
const LazyMonthView = lazy(() => import("./sheets/MonthView").then(m => ({ default: m.MonthView })));
const LazyCompareApps = lazy(() => import("./sheets/CompareApps").then(m => ({ default: m.CompareApps })));
const LazyActivity = lazy(() => import("./jobs/Activity").then(m => ({ default: m.Activity })));
const LazyPitchCheck = lazy(() => import("./pitch/PitchCheck").then(m => ({ default: m.PitchCheck })));

export interface SheetHostProps {
  sheet: Sheet;
  id?: string;
  job?: Job;
  orderSheet?: WideSheet | null;
  readOnDevice?: boolean;
  memberId: string | null;
  language?: Lang;
  onJobUpdate?: (job: Job) => void;
  onJobDone?: (job: Job) => void;
  onJobUndone?: (job: Job) => void;
  onSelectJob?: (job: Job) => void;
  onDo: (d: Do) => void;
  onClose: () => void;
  onShowToast?: (text: string) => void;
  onPromiseSaved?: () => void;
}

/** A sheet that loads itself is chosen here by its name. All the others share one request below. */
export function SheetHost(props: SheetHostProps) {
  const { sheet, id, job, orderSheet, readOnDevice = false, memberId, language = "en", onJobUpdate, onJobDone, onJobUndone, onSelectJob, onDo, onClose, onPromiseSaved } = props;
  const copy = MIRA_COPY[language];
  const [receiptState, setReceiptState] = useState<{
    id: string;
    data: Receipt | null;
    loading: boolean;
    error: string | null;
    savingPdf: boolean;
  } | null>(null);

  const [draftOver, setDraftOver] = useState<{ title: string; text: string } | null>(null);

  const handleSheetDo = (d: Do) => {
    switch (d.kind) {
      case "draft":
        setDraftOver(d);
        return;
      case "receipt":
        setReceiptState({ id: d.id, data: null, loading: true, error: null, savingPdf: false });
        void getReceipt(d.id)
          .then(data => setReceiptState(prev => (prev && prev.id === d.id ? { ...prev, data, loading: false } : prev)))
          .catch(() => setReceiptState(prev => (prev && prev.id === d.id ? { ...prev, loading: false, error: copy.receiptFailed } : prev)));
        return;
      case "ask":
      case "open":
      case "job":
      case "react":
      case "sheet":
      case "focus":
        onDo(d);
        return;
      default: {
        const _exhaustive: never = d;
        return _exhaustive;
      }
    }
  };

  const draftOverlay = draftOver ? (
    <WideSheetView
      sheet={{ sheet, id: "draft", title: draftOver.title, subtitle: "", left: [], right: [] }}
      language={language}
      onClose={() => setDraftOver(null)}
    >
      <DraftCard title={draftOver.title} text={draftOver.text} language={language} onClose={() => setDraftOver(null)} />
    </WideSheetView>
  ) : null;

  const receiptOverlay = receiptState ? (
    <ReceiptSheet
      receipt={receiptState.data}
      loading={receiptState.loading}
      error={receiptState.error}
      language={language}
      savingPdf={receiptState.savingPdf}
      onSavePdf={rid => {
        setReceiptState(prev => (prev && prev.id === rid ? { ...prev, savingPdf: true } : prev));
        void saveReceiptPdf(rid)
          .then(file => {
            const link = document.createElement("a");
            link.href = URL.createObjectURL(file);
            link.download = "mira-working.pdf";
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 1000);
          })
          .catch(() => setReceiptState(prev => (prev && prev.id === rid ? { ...prev, error: copy.receiptFailed } : prev)))
          .finally(() => setReceiptState(prev => (prev && prev.id === rid ? { ...prev, savingPdf: false } : prev)));
      }}
      onClose={() => setReceiptState(null)}
    />
  ) : draftOverlay;

  if (sheet === "pitch") {
    return (
      <Suspense fallback={null}>
        <LazyPitchCheck id={id} memberId={memberId} language={language} onDo={handleSheetDo} onClose={onClose} onPromiseSaved={onPromiseSaved} />
        {receiptOverlay}
      </Suspense>
    );
  }
  if (sheet === "order" && orderSheet) {
    return (
      <Suspense fallback={null}>
        <LazyOrderCheck sheet={orderSheet} language={language} liveVariant onDo={handleSheetDo} onClose={onClose} />
        {receiptOverlay}
      </Suspense>
    );
  }
  if (sheet === "drawer" && job) {
    return (
      <Suspense fallback={null}>
        <LazyDrawer job={job} language={language} readOnDevice={readOnDevice} onUpdate={onJobUpdate} onDone={onJobDone} onUndone={onJobUndone} onClose={onClose} />
        {receiptOverlay}
      </Suspense>
    );
  }
  if (sheet === "activity") {
    return (
      <WideSheetView
        sheet={{ sheet, id: id ?? "", title: copy.activityTitle, subtitle: copy.activitySub, left: [], right: [] }}
        language={language}
        onClose={onClose}
      >
        <Suspense fallback={null}>
          <LazyActivity
            language={language}
            onOpenJob={j => {
              onJobUpdate?.(j);
              onSelectJob?.(j);
              onClose();
            }}
            onUndone={onJobUndone}
          />
        </Suspense>
        {receiptOverlay}
      </WideSheetView>
    );
  }
  return (
    <>
      <LoadedSheet key={`${sheet}:${id ?? ""}`} {...props} onDo={handleSheetDo} />
      {receiptOverlay}
    </>
  );
}

function LoadedSheet({
  sheet,
  id,
  memberId,
  language = "en",
  onDo,
  onClose,
  onShowToast,
  onPromiseSaved,
}: SheetHostProps) {
  const copy = MIRA_COPY[language];
  const [data, setData] = useState<WideSheet | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<{ title: string; text: string } | null>(null);
  const [localToast, setLocalToast] = useState<string | null>(null);
  const [part, setPart] = useState(id);
  const failedText = useRef(copy.receiptFailed);
  failedText.current = copy.receiptFailed;

  useEffect(() => setPart(id), [sheet, id]);
  useEffect(() => {
    const controller = new AbortController();
    setBusy(true);
    setError(null);
    getSheet(sheet, { id: part, member_id: memberId ?? undefined }, controller.signal)
      .then(found => { setData(found); setBusy(false); })
      .catch(err => {
        if (controller.signal.aborted) return;
        const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
        setError(said ?? failedText.current);
        setBusy(false);
      });
    return () => controller.abort();
  }, [sheet, part, memberId]);

  const shown: WideSheet = data ?? { sheet, id: id ?? "", title: busy ? copy.loading : copy.name, subtitle: "", left: [], right: [] };

  if (sheet === "order" && data) {
    return (
      <Suspense fallback={null}>
        <LazyOrderCheck sheet={data} language={language} liveVariant onDo={onDo} onClose={onClose} />
      </Suspense>
    );
  }
  if (sheet === "month" && data) {
    return (
      <Suspense fallback={null}>
        <LazyMonthView sheet={data} memberId={memberId} language={language} onDo={onDo} onClose={onClose} />
      </Suspense>
    );
  }
  if (sheet === "compare" && data) {
    return (
      <Suspense fallback={null}>
        <LazyCompareApps sheet={data} language={language} onDo={onDo} onClose={onClose} />
      </Suspense>
    );
  }
  return (
    <WideSheetView
      sheet={shown}
      language={language}
      busy={busy}
      error={error}
      onClose={onClose}
      onDo={d => {
        if (d.kind === "draft") setDraft(d);
        else if (d.kind === "sheet" && d.sheet === "promises") {
          if (d.id) {
            void savePromiseOnce(d.id)
              .then(() => {
                onPromiseSaved?.();
                if (onShowToast) onShowToast(copy.pitchSavedToast);
                else setLocalToast(copy.pitchSavedToast);
              })
              .catch(err => {
                const said = err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined;
                const msg = said ?? copy.streamFailedText;
                if (onShowToast) onShowToast(msg);
                else setError(msg);
              });
          } else {
            onDo({ kind: "open", href: paths.mutualFunds.vaultPromises() });
          }
        }
        else if (d.kind === "sheet" && d.sheet === sheet) setPart(d.id);   // "Show all 14": the same sheet with more in it
        else onDo(d);
      }}
    >
      {localToast && <div className="mira-sm" role="status">{localToast}</div>}
      {draft && <DraftCard title={draft.title} text={draft.text} language={language} onClose={() => setDraft(null)} />}
    </WideSheetView>
  );
}
