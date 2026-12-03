import { useEffect, useRef, useState } from "react";
import { cancelReportJob, createReport, downloadReportFile, getReportJob } from "./reportsApi";
import type { ReportFile, ReportJob, ReportKind, ReportProgress, ReportStage, SavedReport } from "./reportsTypes";

const EMPTY_PROGRESS: ReportProgress = { line: "", percent: 0, partsDone: 0, partsTotal: 0, partName: null };

export function useReportJob() {
  const [stage, setStage] = useState<ReportStage>("choose");
  const [progress, setProgress] = useState<ReportProgress>(EMPTY_PROGRESS);
  const [saved, setSaved] = useState<SavedReport | null>(null);
  const mounted = useRef(true);
  const generation = useRef(0);
  const active = useRef(false);
  const jobId = useRef<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const file = useRef<ReportFile | null>(null);
  const cancelled = useRef(new Set<number>());
  const urls = useRef(new Map<string, ReturnType<typeof setTimeout>>());

  function stop() {
    if (timer.current !== null) clearTimeout(timer.current);
    timer.current = null;
    active.current = false;
  }
  function releaseUrls() {
    for (const [url, timeout] of urls.current) { clearTimeout(timeout); URL.revokeObjectURL(url); }
    urls.current.clear();
  }
  function invalidateRun() { generation.current++; stop(); }
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; invalidateRun(); releaseUrls(); file.current = null; };
  }, []);

  function download(value: ReportFile) {
    const url = URL.createObjectURL(value.blob);
    const anchor = document.createElement("a");
    anchor.href = url; anchor.download = value.fileName; document.body.append(anchor);
    try { anchor.click(); }
    finally {
      anchor.remove();
      urls.current.set(url, setTimeout(() => { URL.revokeObjectURL(url); urls.current.delete(url); }, 1000));
    }
  }

  async function start(kind: ReportKind, params: Record<string, unknown>, existingJob?: ReportJob): Promise<void> {
    if (active.current || !mounted.current) return;
    const version = ++generation.current;
    active.current = true; jobId.current = null; file.current = null; releaseUrls();
    setSaved(null); setProgress(EMPTY_PROGRESS); setStage("creating");
    const current = () => mounted.current && version === generation.current && active.current;
    let previousPart: string | null = null;
    let completedPart: string | null = null;
    let previousDone = 0;
    function fail() { stop(); setStage("failed"); }
    function update(job: ReportJob) {
      const done = job.parts_done ?? 0;
      const total = job.parts_total ?? 0;
      const name = job.part_name ?? null;
      if (done > previousDone && previousPart && previousPart !== name) completedPart = previousPart;
      previousPart = name; previousDone = done;
      const part = name ? `${name}'s part (${Math.min(done + 1, total)} of ${total})…` : "";
      setProgress({
        line: completedPart && part ? `${completedPart}'s part done · ${part}` : part,
        percent: job.status === "ready" ? 100 : total > 0 ? Math.min(100, Math.max(0, done / total * 100)) : 0,
        partsDone: done, partsTotal: total, partName: name,
      });
    }
    const schedule = () => { if (current()) timer.current = setTimeout(() => { void poll(); }, 1000); };
    async function consume(job: ReportJob) {
      if (!current()) return;
      update(job);
      if (job.status === "preparing") { schedule(); return; }
      if (job.status === "failed") { fail(); return; }
      if (job.status === "cancelled") { stop(); setStage("choose"); return; }
      const downloaded = await downloadReportFile(job.job_id);
      if (!current()) return;
      file.current = downloaded; download(downloaded); stop();
      setSaved({ fileName: downloaded.fileName, chips: job.chips ?? [], vaultFull: job.vault_full ?? false });
      setStage("saved");
    }
    async function poll() {
      try { await consume(await getReportJob(jobId.current!)); }
      catch { if (current()) fail(); }
    }
    try {
      const job = existingJob ?? await createReport(kind, params);
      if (!current()) {
        if (cancelled.current.delete(version)) await cancelReportJob(job.job_id).catch(() => {});
        return;
      }
      jobId.current = job.job_id;
      await consume(job);
    } catch { if (current()) fail(); }
  }

  async function cancel(): Promise<void> {
    if (!jobId.current && active.current) cancelled.current.add(generation.current);
    generation.current++; stop();
    const id = jobId.current; jobId.current = null; file.current = null; releaseUrls();
    setSaved(null); setProgress(EMPTY_PROGRESS); setStage("choose");
    if (id) await cancelReportJob(id).catch(() => {});
  }
  function downloadAgain() { if (file.current && mounted.current) download(file.current); }
  return { stage, progress, saved, start, cancel, downloadAgain,
    follow: (job: ReportJob) => start(job.kind ?? "tax", {}, job) };
}
