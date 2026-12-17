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
      downloadAgain: report.downloadAgain,
    });
  }, [jobId, report.stage, report.progress.percent, report.downloadAgain]);

  return null;
}
