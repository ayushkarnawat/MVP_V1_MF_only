import { useState } from "react";
import {
  computeCollectNumbers,
  duplicateLabelsSet,
  duplicateNoteLabel,
  formatFoundDateUtc,
  missingStatusLabel,
  moreFilesSummary,
  receivedStatusLabel,
  sendingNoteLabel,
  uploadPctLabel,
} from "./copy/U2";
import type { Intake, IntakeFile, LocalNote, PanelUpload } from "./types";
import "./panel.css";
import "./collect.css";

export interface FileChecklistProps {
  intake: Intake;
  uploads: PanelUpload[];
  notes: LocalNote[];
  closed: string[];
  rows: number;
  choosing?: boolean;
  onClosed?: (labels: string[]) => void;
  selected?: string[];
  onToggle?: (label: string) => void;
}

interface ChecklistRow {
  key: string;
  label: string;
  sub: string | null;
  status: string;
  toneClass: string;
}

function minuteOf(iso: string): number {
  return Math.floor(Date.parse(iso) / 60000);
}

function sortReceivedFiles(files: IntakeFile[]): IntakeFile[] {
  return files
    .map((file, index) => ({ file, index }))
    .sort((a, b) => {
      const diff = minuteOf(b.file.received_at) - minuteOf(a.file.received_at);
      return diff !== 0 ? diff : a.index - b.index;
    })
    .map((entry) => entry.file);
}

function receivedSubtitle(file: IntakeFile, duplicates: Set<string>): string | null {
  if (duplicates.has(file.label)) {
    return duplicateNoteLabel;
  }
  return file.date_found ? formatFoundDateUtc(file.date_found) : null;
}

export function FileChecklist({
  intake,
  uploads,
  notes,
  closed,
  rows,
  choosing = false,
  selected,
  onToggle,
}: FileChecklistProps) {
  const [expanded, setExpanded] = useState(false);
  const [internalSelected, setInternalSelected] = useState<string[]>([]);

  const { missing } = computeCollectNumbers(intake, uploads, closed);
  const duplicates = duplicateLabelsSet(notes);
  const sortedReceived = sortReceivedFiles(intake.files);

  if (choosing) {
    const activeSelected = selected ?? internalSelected;
    const selectedSet = new Set(activeSelected);
    const handleToggle = (label: string) => {
      if (onToggle) {
        onToggle(label);
        return;
      }
      setInternalSelected((prev) =>
        prev.includes(label) ? prev.filter((item) => item !== label) : [...prev, label],
      );
    };

    return (
      <div className="amc-sec amc-sec-list" data-testid="amc-files">
        {missing.map((label) => (
          <label
            key={label}
            className="amc-file-row amc-file-choice"
            data-testid="amc-file-row"
          >
            <input
              type="checkbox"
              className="amc-file-check"
              checked={selectedSet.has(label)}
              onChange={() => handleToggle(label)}
            />
            <span className="amc-er-name">{label}</span>
          </label>
        ))}
      </div>
    );
  }

  const receivedCount = sortedReceived.length;
  const uploadCount = uploads.length;
  const missingCount = missing.length;

  let takeU = Math.min(uploadCount, 1, rows);
  let takeM = Math.min(missingCount, 2, Math.max(0, rows - takeU));
  let takeR = Math.min(receivedCount, Math.max(0, rows - takeU - takeM));

  let free = Math.max(0, rows - (takeR + takeU + takeM));
  if (free > 0) {
    const addR = Math.min(free, receivedCount - takeR);
    takeR += addR;
    free -= addR;
  }
  if (free > 0) {
    const addM = Math.min(free, missingCount - takeM);
    takeM += addM;
    free -= addM;
  }
  if (free > 0) {
    const addU = Math.min(free, uploadCount - takeU);
    takeU += addU;
  }

  const visibleReceived = expanded ? sortedReceived : sortedReceived.slice(0, takeR);
  const visibleUploads = expanded ? uploads : uploads.slice(0, takeU);
  const visibleMissing = expanded ? missing : missing.slice(0, takeM);

  const visibleRows: ChecklistRow[] = [
    ...visibleReceived.map((file, index) => ({
      key: `r-${file.sha256}-${index}`,
      label: file.label,
      sub: receivedSubtitle(file, duplicates),
      status: receivedStatusLabel,
      toneClass: "amc-tone-ok",
    })),
    ...visibleUploads.map((upload, index) => ({
      key: `u-${upload.name}-${index}`,
      label: upload.label,
      sub: sendingNoteLabel,
      status: uploadPctLabel(upload.pct),
      toneClass: "amc-tone-muted",
    })),
    ...visibleMissing.map((label) => ({
      key: `m-${label}`,
      label,
      sub: null,
      status: missingStatusLabel,
      toneClass: "amc-tone-warn",
    })),
  ];

  const moreText = moreFilesSummary(missingCount - takeM, receivedCount - takeR);

  return (
    <div className="amc-sec amc-sec-list" data-testid="amc-files">
      {visibleRows.map((row) => (
        <div key={row.key} className="amc-file-row" data-testid="amc-file-row">
          <div className="amc-er-main">
            <div className="amc-er-name">{row.label}</div>
            {row.sub ? <div className="amc-mu2">{row.sub}</div> : null}
          </div>
          <span className={`amc-er-status ${row.toneClass}`}>{row.status}</span>
        </div>
      ))}
      {moreText ? (
        <button
          type="button"
          data-clickable=""
          data-effect="toggle-files"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          className="amc-files-more"
          data-testid="amc-files-more"
        >
          {moreText}
        </button>
      ) : null}
    </div>
  );
}
