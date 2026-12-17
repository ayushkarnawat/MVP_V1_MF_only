import { useSyncExternalStore } from "react";
import type { ReportJob, ReportStage } from "../../lib/reports/reportsTypes";

export interface BackgroundReportEntry {
  job: ReportJob;
  stage: ReportStage;
  percent: number;
  downloadAgain: (() => void) | null;
}

let currentEntry: BackgroundReportEntry | null = null;
const listeners = new Set<() => void>();

function notify() {
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

function getSnapshot(): BackgroundReportEntry | null {
  return currentEntry;
}

export function handOffReportJob(job: ReportJob, initialPercent = 0): void {
  currentEntry = {
    job,
    stage: "creating",
    percent: initialPercent,
    downloadAgain: null,
  };
  notify();
}

export function updateBackgroundReport(patch: Partial<BackgroundReportEntry>): void {
  if (!currentEntry) return;
  currentEntry = { ...currentEntry, ...patch };
  notify();
}

export function clearBackgroundReport(): void {
  if (currentEntry === null) return;
  currentEntry = null;
  notify();
}

export function useBackgroundReport(): BackgroundReportEntry | null {
  return useSyncExternalStore(subscribe, getSnapshot, getSnapshot);
}
