import { useEffect, useState } from "react";
import { Check, Info } from "lucide-react";
import { useScope } from "@/shell/scope/ScopeContext";
import { getFolioHealth } from "./api";
import { CountsStrip } from "./CountsStrip";
import { FixDrawer } from "./FixDrawer";
import { folioHealthCopy as copy } from "./folioHealthCopy";
import { HealthTable } from "./HealthTable";
import type { FolioHealthOut, HealthRow } from "./types";
import { WhatWeCheckDialog } from "./WhatWeCheckDialog";
import styles from "./folioHealth.module.css";

interface FolioHealthPageProps {
  mfcLive?: boolean;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDate(iso: string | null): string {
  if (!iso) return "";
  const parts = iso.slice(0, 10).split("-");
  if (parts.length !== 3) return iso;
  const month = MONTHS[Number(parts[1]) - 1];
  const day = Number(parts[2]);
  if (!month || Number.isNaN(day)) return iso;
  return `${day} ${month} ${parts[0]}`;
}

export function FolioHealthPage({ mfcLive = false }: FolioHealthPageProps) {
  const { viewMode, memberId } = useScope();
  const effectiveMemberId = viewMode === "member" && memberId ? memberId : undefined;

  const [view, setView] = useState<"attention" | "all">("attention");
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [data, setData] = useState<FolioHealthOut | null>(null);
  const [checkDialogOpen, setCheckDialogOpen] = useState(false);
  const [selectedRow, setSelectedRow] = useState<HealthRow | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setStatus("loading");
    const params = effectiveMemberId !== undefined ? { memberId: effectiveMemberId, view } : { view };
    getFolioHealth(params)
      .then(result => {
        if (!active) return;
        setData(result);
        setStatus("ready");
      })
      .catch(() => {
        if (!active) return;
        setStatus("error");
      });
    return () => {
      active = false;
    };
  }, [effectiveMemberId, view, reloadKey]);

  const isContactsView = Boolean(data?.banners.some(banner => banner.kind === "cas_contact"));
  const isAllGood = Boolean(
    status === "ready" &&
    data &&
    data.folio_count > 0 &&
    view === "attention" &&
    data.rows.length === 0 &&
    data.counts.all_good > 0,
  );

  return (
    <div data-testid="mf-fh-page" className={styles.page}>
      <div className={styles.card}>
        <div className={styles.fb}>
          <div>
            <div className={styles.f}>
              <h2 className={styles.h2}>{copy.title}</h2>
              <span className={styles.newBadge}>{copy.badge}</span>
            </div>
            {data && <div className={styles.sub}>{copy.sub(data.folio_count)}</div>}
          </div>
          <div className={styles.controls}>
            <div className={styles.seg}>
              <button
                type="button"
                data-testid="mf-fh-seg-attention"
                data-clickable
                data-effect="switch-folio-health-view"
                aria-pressed={view === "attention"}
                className={view === "attention" ? styles.segActive : styles.segBtn}
                onClick={() => setView("attention")}
              >
                {copy.attention}
              </button>
              <button
                type="button"
                data-testid="mf-fh-seg-all"
                data-clickable
                data-effect="switch-folio-health-view"
                aria-pressed={view === "all"}
                className={view === "all" ? styles.segActive : styles.segBtn}
                onClick={() => setView("all")}
              >
                {copy.all}
              </button>
            </div>
            <button
              type="button"
              data-testid="mf-fh-what-we-check"
              data-clickable
              data-effect="open-what-we-check"
              className={styles.btnOutlineSm}
              onClick={() => setCheckDialogOpen(true)}
            >
              <Info size={15} aria-hidden="true" />
              {copy.whatWeCheck}
            </button>
          </div>
        </div>
      </div>

      {data && (
        <div className={styles.asOf}>
          {copy.dataAsOn} {formatDate(data.as_of)}
        </div>
      )}

      {status === "loading" && (
        <div role="status" className={styles.stateCard}>
          {copy.loading}
        </div>
      )}

      {status === "error" && (
        <div role="alert" className={styles.stateCard}>
          {copy.error}
        </div>
      )}

      {status === "ready" && data && data.folio_count === 0 && (
        <div className={styles.stateCard}>{copy.empty}</div>
      )}

      {status === "ready" && data && data.folio_count > 0 && (
        <>
          <CountsStrip counts={data.counts} />

          {data.banners.map((banner, idx) => (
            <div key={`${banner.kind}-${banner.member_name}-${idx}`} data-testid="mf-fh-banner" className={styles.banInfo}>
              <Info size={16} aria-hidden="true" />
              {banner.kind === "unknown_summary" ? (
                <span>
                  <b>{copy.unknownTitle(banner.member_name, banner.count)}</b> {copy.unknownBody}{" "}
                  <button
                    type="button"
                    data-clickable
                    data-effect="open-what-we-check"
                    className={styles.linkBtn}
                    onClick={() => setCheckDialogOpen(true)}
                  >
                    {copy.howToRequest}
                  </button>
                </span>
              ) : (
                <span>
                  <b>{copy.casContactTitle(banner.member_name)}</b> {copy.casContactBody(banner.email_masked ?? "")}
                </span>
              )}
            </div>
          ))}

          {isAllGood ? (
            <div data-testid="mf-fh-allgood" className={styles.allGoodCard}>
              <span className={styles.allGoodIcon}>
                <Check size={26} aria-hidden="true" />
              </span>
              <h3 className={styles.h2}>{copy.allGoodTitle(data.folio_count)}</h3>
              <div className={styles.allGoodBody}>{copy.allGoodBody}</div>
            </div>
          ) : view === "all" ? (
            <div className={styles.tableCard}>
              <HealthTable
                rows={data.all_folios}
                variant="all"
                onFix={setSelectedRow}
                onWhy={setSelectedRow}
              />
            </div>
          ) : (
            <div className={styles.tableCard}>
              <HealthTable
                rows={data.rows}
                variant={isContactsView ? "contacts" : "attention"}
                onFix={setSelectedRow}
                onWhy={setSelectedRow}
              />
            </div>
          )}
        </>
      )}

      <div className={styles.disc}>{copy.standardLine}</div>

      {checkDialogOpen && <WhatWeCheckDialog onClose={() => setCheckDialogOpen(false)} />}
      <FixDrawer
        row={selectedRow}
        context={{
          memberName: selectedRow?.member_name ?? "",
          fundName: selectedRow?.fund_name ?? "",
          registrar: null,
          mfcLive,
        }}
        onClose={() => setSelectedRow(null)}
        onSubmitted={() => setReloadKey(k => k + 1)}
      />
    </div>
  );
}
