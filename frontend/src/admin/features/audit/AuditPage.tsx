import { useEffect, useState } from "react";
import { exportAuditCsvUrl, fetchAudit, verifyChain } from "./auditApi";
import type { AuditFilter, AuditResponse, ChainReport } from "./auditApi";
import { auditCopy } from "./auditCopy";
import { AuditFilters } from "./AuditFilters";
import { AuditTable } from "./AuditTable";
import { ChainNotice } from "./ChainNotice";
import "./auditPage.css";

interface AuditPageProps {
  initialData?: AuditResponse | null;
  initialFilter?: AuditFilter;
  initialChain?: ChainReport;
  nowIso?: string;
}

export function AuditPage({ initialData, initialFilter, initialChain, nowIso }: AuditPageProps) {
  const [filter, setFilter] = useState<AuditFilter>(initialFilter ?? {});
  const [data, setData] = useState<AuditResponse | null>(initialData ?? null);
  const [chain, setChain] = useState<ChainReport | null>(initialChain ?? null);
  const [loading, setLoading] = useState<boolean>(initialData === undefined || initialData === null);
  const [loadingMore, setLoadingMore] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initialData !== undefined && initialData !== null) return;
    let cancelled = false;
    fetchAudit(filter)
      .then(result => {
        if (!cancelled) {
          setData(result);
          setLoading(false);
        }
      })
      .catch(err => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : String(err));
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (initialChain !== undefined) return;
    let cancelled = false;
    verifyChain()
      .then(report => {
        if (!cancelled) setChain(report);
      })
      .catch(() => {
        // Chain verification failure is non-blocking for log display.
      });
    return () => {
      cancelled = true;
    };
  }, [initialChain]);

  async function handleFilterChange(nextFilter: AuditFilter) {
    setFilter(nextFilter);
    setLoading(true);
    setError(null);
    try {
      const result = await fetchAudit(nextFilter);
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  async function handleLoadMore() {
    if (!data?.next || loadingMore) return;
    setLoadingMore(true);
    setError(null);
    try {
      const result = await fetchAudit({ ...filter, cursor: data.next });
      setData(prev =>
        prev
          ? { rows: [...prev.rows, ...result.rows], total: result.total, next: result.next }
          : result,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoadingMore(false);
    }
  }

  const effectiveNow = nowIso ?? new Date().toISOString();

  return (
    <div>
      <div className="mf-ad-audit-ph">
        <div>
          <h1>{auditCopy.title}</h1>
          <div className="mf-ad-audit-sub">{auditCopy.subtitle}</div>
        </div>
        <div>
          <a
            href={exportAuditCsvUrl(filter)}
            data-testid="mf-ad-audit-export"
            className="mf-ad-audit-btn mf-ad-audit-btn-o mf-ad-audit-btn-s"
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
              <path d="M12 4v11M7 10l5 5 5-5M5 20h14" />
            </svg>
            {auditCopy.exportCsv}
          </a>
        </div>
      </div>

      <ChainNotice chain={chain} />

      {error && (
        <div role="alert" className="mf-ad-audit-ban">
          {error}
        </div>
      )}

      <AuditFilters
        filter={filter}
        rows={data?.rows ?? []}
        total={data?.total ?? null}
        nowIso={effectiveNow}
        onChange={handleFilterChange}
      />

      <AuditTable rows={data?.rows ?? null} loading={loading} />

      {data?.next && (
        <div className="mf-ad-audit-more-wrap">
          <button
            type="button"
            data-clickable
            data-effect="audit.more"
            data-testid="mf-ad-audit-more"
            className="mf-ad-audit-btn mf-ad-audit-btn-o mf-ad-audit-btn-s"
            disabled={loadingMore}
            onClick={handleLoadMore}
          >
            {auditCopy.NEW_more}
          </button>
        </div>
      )}
    </div>
  );
}
