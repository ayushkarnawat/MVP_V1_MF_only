import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "./copy";
import { DraftCard } from "./DraftCard";
import { getSheet } from "./miraApi";
import type { Do, Job, Lang, Sheet, WideSheet } from "./types";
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
  memberId: string | null;
  language?: Lang;
  onJobUpdate?: (job: Job) => void;
  onJobDone?: (job: Job) => void;
  onDo: (d: Do) => void;
  onClose: () => void;
}

/** A sheet that loads itself is chosen here by its name. All the others share one request below. */
export function SheetHost(props: SheetHostProps) {
  const { sheet, id, job, memberId, language = "en", onJobUpdate, onJobDone, onDo, onClose } = props;
  const copy = MIRA_COPY[language];
  if (sheet === "pitch") {
    return (
      <Suspense fallback={null}>
        <LazyPitchCheck id={id} memberId={memberId} language={language} onDo={onDo} onClose={onClose} />
      </Suspense>
    );
  }
  if (sheet === "drawer" && job) {
    return (
      <Suspense fallback={null}>
        <LazyDrawer job={job} language={language} onUpdate={onJobUpdate} onDone={onJobDone} onClose={onClose} />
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
          <LazyActivity language={language} onOpenJob={j => { onJobUpdate?.(j); onClose(); }} />
        </Suspense>
      </WideSheetView>
    );
  }
  return <LoadedSheet {...props} />;
}

function LoadedSheet({
  sheet,
  id,
  memberId,
  language = "en",
  onDo,
  onClose,
}: SheetHostProps) {
  const copy = MIRA_COPY[language];
  const [data, setData] = useState<WideSheet | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<{ title: string; text: string } | null>(null);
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
        else if (d.kind === "sheet" && d.sheet === sheet) setPart(d.id);   // "Show all 14": the same sheet with more in it
        else onDo(d);
      }}
    >
      {draft && <DraftCard title={draft.title} text={draft.text} language={language} onClose={() => setDraft(null)} />}
    </WideSheetView>
  );
}
