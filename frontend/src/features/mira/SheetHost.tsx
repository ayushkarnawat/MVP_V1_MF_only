import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "./copy";
import { DraftCard } from "./DraftCard";
import { getSheet } from "./miraApi";
import type { Do, Lang, Sheet, WideSheet } from "./types";
import { WideSheetView } from "./WideSheet";

const LazyPitchCheck = lazy(() => import("./pitch/PitchCheck").then(m => ({ default: m.PitchCheck })));

export interface SheetHostProps {
  sheet: Sheet;
  id?: string;
  memberId: string | null;
  language?: Lang;
  onDo: (d: Do) => void;
  onClose: () => void;
}

/** Any wide sheet that needs nothing but its blocks. A sheet with a screen of its own is chosen here by its name. */
export function SheetHost({ sheet, id, memberId, language = "en", onDo, onClose }: SheetHostProps) {
  if (sheet === "pitch") {
    return (
      <Suspense fallback={null}>
        <LazyPitchCheck id={id} memberId={memberId} language={language} onDo={onDo} onClose={onClose} />
      </Suspense>
    );
  }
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
