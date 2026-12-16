import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate, useParams } from "react-router";
import type { ReferenceTab } from "../../lib/adminModulesTypes";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { ReasonField } from "../../ui/ReasonField";
import { Segmented } from "../../ui/Segmented";
import { ClassesChangedTable } from "./ClassesChangedTable";
import { ClassOverridesTable } from "./ClassOverridesTable";
import type { ClassChangedRow, ClassOverrideRow } from "./debtTypes";
import {
  fetchClassesChanged,
  fetchClassOverrides,
  fetchReference,
  keepOldReference,
  verifyReference,
  type ReferenceData,
  type ReferenceEntry,
} from "./referenceApi";
import { referenceCopy as copy } from "./referenceCopy";
import { StatusChip, VerifyPanel } from "./VerifyPanel";
import "./referencePage.css";

type DebtReferenceTab = "class_overrides" | "classes_changed" | "unknown_headings";
type AnyReferenceTab = ReferenceTab | DebtReferenceTab;

const ALL_TABS: { value: AnyReferenceTab; label: string }[] = [
  { value: "escalation", label: copy.segments[0] },
  { value: "exit_loads", label: copy.segments[1] },
  { value: "tax_class_overrides", label: copy.segments[2] },
  { value: "sebi_registers", label: copy.segments[3] },
  { value: "arn_cache", label: copy.segments[4] },
  { value: "class_overrides", label: copy.debtTabs[0] },
  { value: "classes_changed", label: copy.debtTabs[1] },
  { value: "unknown_headings", label: copy.debtTabs[2] },
];

export interface ReferencePageProps {
  initialData?: ReferenceData;
  me?: AdminMe;
}

function countToVerify(rows: ReferenceEntry[]): number {
  return rows.filter((row) => !row.status.toLowerCase().startsWith("verified")).length;
}

export function ReferencePage({ initialData, me }: ReferencePageProps) {
  const params = useParams<{ tab?: string }>();
  const navigate = useNavigate();
  const isReviewer = Boolean(me?.role === "reviewer");
  const canEdit = Boolean(me?.permissions.includes("refdata.edit"));
  const [escalationCount, setEscalationCount] = useState<number | null>(() =>
    initialData?.tab === "escalation" ? countToVerify(initialData.rows) : null,
  );
  const allTabs = ALL_TABS.map((item) =>
    item.value === "escalation"
      ? { ...item, label: copy.escalationToVerify(escalationCount ?? 0) }
      : item,
  );
  const segments = isReviewer
    ? allTabs.filter((item) => item.value === "tax_class_overrides")
    : allTabs;
  const fallbackTab: AnyReferenceTab = isReviewer
    ? "tax_class_overrides"
    : initialData?.tab ?? segments[0].value;
  const routeTab = segments.find((item) => item.value === params.tab)?.value;

  const [activeTab, setActiveTab] = useState<AnyReferenceTab>(routeTab ?? fallbackTab);
  const [data, setData] = useState<ReferenceData | null>(() => {
    if (!initialData) return null;
    if (isReviewer && initialData.tab !== "tax_class_overrides") {
      return {
        tab: "tax_class_overrides",
        rows: [],
        selected_id: "",
        current_email: "",
        fetched_email: "",
        phone: "",
      };
    }
    return initialData;
  });
  const [classesChangedRows, setClassesChangedRows] = useState<ClassChangedRow[]>([]);
  const [classOverrideRows, setClassOverrideRows] = useState<ClassOverrideRow[]>([]);
  const [debtLoading, setDebtLoading] = useState(false);
  const [selectedId, setSelectedId] = useState<string>(initialData?.selected_id ?? "");
  const [dialogAction, setDialogAction] = useState<"verify" | "keep-old" | null>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const dialogTitleId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (routeTab) {
      setActiveTab(routeTab);
    } else if (params.tab !== undefined) {
      setActiveTab(fallbackTab);
    }
  }, [routeTab, params.tab, fallbackTab]);

  useEffect(() => {
    if (initialData) return;
    let active = true;
    setErrorMessage(null);

    if (activeTab === "classes_changed") {
      setDebtLoading(true);
      fetchClassesChanged()
        .then((res) => {
          if (active) setClassesChangedRows(res);
        })
        .catch(() => {
          if (active) setErrorMessage(copy.NEW_error);
        })
        .finally(() => {
          if (active) setDebtLoading(false);
        });
      return () => {
        active = false;
      };
    }

    if (activeTab === "class_overrides") {
      setDebtLoading(true);
      fetchClassOverrides()
        .then((res) => {
          if (active) setClassOverrideRows(res);
        })
        .catch(() => {
          if (active) setErrorMessage(copy.NEW_error);
        })
        .finally(() => {
          if (active) setDebtLoading(false);
        });
      return () => {
        active = false;
      };
    }

    if (activeTab === "unknown_headings") {
      setDebtLoading(false);
      return () => {
        active = false;
      };
    }

    fetchReference(activeTab)
      .then((res) => {
        if (!active) return;
        setData(res);
        if (activeTab === "escalation") {
          setEscalationCount(countToVerify(res.rows));
        }
        setSelectedId(res.selected_id || res.rows[0]?.id || "");
      })
      .catch(() => {
        if (active) setStatusMessage(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [initialData, activeTab]);

  function handleTabChange(nextTab: AnyReferenceTab) {
    setActiveTab(nextTab);
    navigate(`/admin/reference/${nextTab}`);
  }

  function openDialog(action: "verify" | "keep-old", button: HTMLButtonElement) {
    triggerRef.current = button;
    setDialogAction(action);
    setReason("");
    setReasonError(null);
  }

  function closeDialog() {
    setDialogAction(null);
    setReasonError(null);
    triggerRef.current?.focus();
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeDialog();
    }
  }

  const rows = data?.rows ?? [];
  const selectedRow = rows.find((r) => r.id === selectedId) ?? rows[0] ?? null;

  async function handleConfirm() {
    if (!selectedRow || !dialogAction) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.NEW_error);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    try {
      if (dialogAction === "verify") {
        await verifyReference(selectedRow.id, trimmed);
      } else {
        await keepOldReference(selectedRow.id, trimmed);
      }
      setStatusMessage(copy.NEW_saved);
      closeDialog();
    } catch {
      setReasonError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  const showVerifyPanel = Boolean(!isReviewer && activeTab === "escalation" && selectedRow && data);

  const tableRows = rows.map((row) => [
    row.kind,
    <button
      key={row.id}
      type="button"
      className="ufa-ref-row-btn"
      data-clickable=""
      data-effect="select-reference-row"
      onClick={() => setSelectedId(row.id)}
    >
      {row.name}
    </button>,
    row.fetched_value,
    row.source_label,
    <StatusChip key={`${row.id}-status`} status={row.status} />,
  ]);

  return (
    <div>
      <div className="ufa-ref-ph">
        <div>
          <h1 className="ufa-ref-h1">{copy.title}</h1>
          <div className="ufa-ref-sub">{copy.subtitle}</div>
        </div>
        {canEdit ? (
          <div className="ufa-ref-actions">
            <button
              type="button"
              className="ufa-btn ufa-btn-o ufa-btn-s"
              data-clickable=""
              data-effect="refetch-sources"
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
                <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
              </svg>
              {copy.refetch}
            </button>
            <button
              type="button"
              className="ufa-btn ufa-btn-s"
              data-clickable=""
              data-effect="add-reference-row"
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
                <path d="M12 5v14M5 12h14" />
              </svg>
              {copy.addRow}
            </button>
          </div>
        ) : null}
      </div>

      <Segmented
        value={activeTab}
        onChange={handleTabChange}
        items={segments}
        testId="mf-ad-reference-seg"
      />

      {statusMessage ? (
        <div className="ufa-ref-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      {errorMessage ? (
        <div className="ufa-ref-status">
          <Banner tone="neg" role="alert">
            {errorMessage}
          </Banner>
        </div>
      ) : null}

      {activeTab === "classes_changed" ? (
        <ClassesChangedTable rows={classesChangedRows} loading={debtLoading} />
      ) : activeTab === "class_overrides" ? (
        <ClassOverridesTable rows={classOverrideRows} loading={debtLoading} />
      ) : activeTab === "unknown_headings" ? (
        <div className="ufa-card">
          <div className="ufa-ref-empty">{copy.NEW_empty}</div>
        </div>
      ) : (
        <div className={showVerifyPanel ? "ufa-ref-grid" : "ufa-ref-grid-single"}>
          <DataTable
            compact
            heads={[...copy.headers]}
            rows={tableRows}
            rowTestIds={rows.map(() => "mf-ad-reference-row")}
            empty={<div className="ufa-ref-empty">{copy.NEW_empty}</div>}
          />

          {showVerifyPanel && selectedRow && data ? (
            <VerifyPanel
              entry={selectedRow}
              data={data}
              canWrite={canEdit}
              onAction={openDialog}
            />
          ) : null}
        </div>
      )}

      {dialogAction ? (
        <>
          <div className="ufa-ref-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={dialogTitleId}
            tabIndex={-1}
            className="ufa-ref-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={dialogTitleId} className="ufa-h2">
              {dialogAction === "verify" ? copy.verify : copy.keepOld}
            </h2>
            <ReasonField
              value={reason}
              onChange={setReason}
              label={copy.NEW_reason}
              error={reasonError}
            />
            <div className="ufa-ref-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o"
                data-clickable=""
                data-effect="cancel-reference-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn"
                data-clickable=""
                data-effect="confirm-reference-dialog"
                disabled={submitting}
                onClick={handleConfirm}
              >
                {copy.NEW_confirm}
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
