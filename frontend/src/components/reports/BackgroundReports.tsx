import { useEffect, useRef } from "react";
import { useReportJob } from "../../lib/reports/useReportJob";
import {
  updateBackgroundReport,
  useBackgroundReport,
} from "./backgroundReports";

export function BackgroundReports() {
  const entry = useBackgroundReport();
  const report = useReportJob();
  const followRef = useRef(report.follow);
  followRef.current = report.follow;
  const downloadRef = useRef(report.downloadAgain);
  downloadRef.current = report.downloadAgain;
  // Stable wrapper: a new function every render would re-run the effect below and loop.
  const downloadAgain = useRef(() => downloadRef.current()).current;
  const activeJobIdRef = useRef<string | null>(null);

  const jobId = entry?.job.job_id ?? null;

  useEffect(() => {
    if (!entry || !jobId) {
      activeJobIdRef.current = null;
      return;
    }
    if (activeJobIdRef.current === jobId) return;
    activeJobIdRef.current = jobId;
    void followRef.current(entry.job);
  }, [entry, jobId]);

  useEffect(() => {
    if (!jobId || activeJobIdRef.current !== jobId) return;
    if (report.stage === "choose") return;
    updateBackgroundReport({
      stage: report.stage,
      percent: report.progress.percent,
      downloadAgain,
    });
  }, [jobId, report.stage, report.progress.percent, downloadAgain]);

  return null;
}
