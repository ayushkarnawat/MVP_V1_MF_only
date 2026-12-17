import { useEffect, useRef } from "react";
import { useReportJob } from "../../lib/reports/useReportJob";
import type { ReportJob } from "../../lib/reports/reportsTypes";
import { handOffReportJob } from "./backgroundReports";
import { ReportProgress } from "./ReportProgress";

export function ReportJobFlow({ job, onClose, onChoose, taxYear, ruleVersion }: {
  job: ReportJob; onClose: () => void; onChoose: () => void; taxYear?: string; ruleVersion?: string;
}) {
  const report = useReportJob();
  const follow = useRef(report.follow);
  useEffect(() => { void follow.current(job); }, [job]);
  return <ReportProgress stage={report.stage} progress={report.progress} saved={report.saved}
    taxYear={taxYear} ruleVersion={ruleVersion} onCancel={() => { void report.cancel(); onClose(); }}
    onRunInBackground={() => { handOffReportJob(job, report.progress.percent); onClose(); }}
    onDownloadAgain={report.downloadAgain} onDone={onClose} onTryAgain={() => { onClose(); onChoose(); }} />;
}
