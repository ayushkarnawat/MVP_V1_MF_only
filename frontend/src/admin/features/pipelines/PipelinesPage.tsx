import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { useNavigate } from "react-router";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { Segmented } from "../../ui/Segmented";
import { DueList } from "./DueList";
import { fetchDueList, uploadIntake, type DueListData } from "./pipelinesApi";
import { pipelinesCopy as copy } from "./pipelinesCopy";
import "./pipelinesPage.css";

export interface PipelinesPageProps {
  initialData?: DueListData;
  me?: AdminMe;
}

const SEG_KEYS = ["due", "intake", "jobs", "coverage"] as const;
type SegmentKey = (typeof SEG_KEYS)[number];

const ALLOWED_EXTENSIONS = /\.(pdf|xls|xlsx|zip)$/i;
const MAX_UPLOAD_BYTES = 25 * 1024 * 1024;

export function PipelinesPage({ initialData, me }: PipelinesPageProps) {
  const navigate = useNavigate();
  const [data, setData] = useState<DueListData | null>(initialData ?? null);
  const [segment, setSegment] = useState<SegmentKey>("due");
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const canRun = Boolean(me?.permissions.includes("pipelines.run"));

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchDueList("2026-11-30")
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) setError(copy.NEW_notAvailable);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function handleSegmentChange(next: SegmentKey) {
    setSegment(next);
    if (next === "intake") {
      navigate("/admin/pipelines/intake");
    }
  }

  async function handleFilesSelected(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    event.target.value = "";
    if (files.length === 0) return;
    const invalid = files.some(
      (file) => !ALLOWED_EXTENSIONS.test(file.name) || file.size > MAX_UPLOAD_BYTES
    );
    if (invalid) {
      setError(copy.NEW_uploadError);
      return;
    }
    setError(null);
    try {
      await uploadIntake(files);
      navigate("/admin/pipelines/intake");
    } catch {
      setError(copy.NEW_uploadError);
    }
  }

  const rows = data?.rows ?? [];

  return (
    <div>
      <div className="ufa-pl-ph">
        <div>
          <h1 className="ufa-pl-h1">{copy.title}</h1>
          <div className="ufa-pl-sub">{copy.subtitle}</div>
        </div>
        <div className="ufa-pl-actions">
          {canRun ? (
            <>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.xls,.xlsx,.zip"
                className="ufa-pl-hidden-input"
                onChange={handleFilesSelected}
              />
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                data-testid="mf-ad-pipelines-drop"
                data-clickable=""
                data-effect="open-intake-drop"
                onClick={() => fileInputRef.current?.click()}
              >
                <svg
                  viewBox="0 0 24 24"
                  width="14"
                  height="14"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M12 16V4M7 9l5-5 5 5" />
                  <path d="M4 16v4h16v-4" />
                </svg>
                {copy.dropFiles}
              </button>
            </>
          ) : null}
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-clickable=""
            data-effect="open-collector"
            onClick={() => navigate("/admin/pipelines/intake")}
          >
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M14 5h5v5M19 5l-9 9" />
              <path d="M19 13v5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5" />
            </svg>
            {copy.collector}
          </button>
        </div>
      </div>

      <Segmented
        testId="mf-ad-pipelines-seg"
        value={segment}
        onChange={handleSegmentChange}
        items={copy.segments.map((label, index) => ({
          value: SEG_KEYS[index],
          label,
        }))}
      />

      {error ? (
        <div className="ufa-pl-ban-wrap">
          <Banner tone="neg" role="alert">
            {error}
          </Banner>
        </div>
      ) : null}

      <div className="ufa-pl-ban-wrap">
        <Banner tone="warn">
          <b>{copy.lateTitle}</b> <span>{copy.lateBody}</span>
        </Banner>
      </div>

      <DueList rows={rows} />

      <div className="ufa-pl-footer">{copy.footer}</div>
    </div>
  );
}
