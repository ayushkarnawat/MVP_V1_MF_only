import { useCallback, useEffect, useRef, useState } from "react";
import { Chip } from "../../components/Chip";
import { AdminRequestError } from "../../lib/adminApi";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { Segmented } from "../../ui/Segmented";
import { DecisionDialog } from "./DecisionDialog";
import {
  checkNow,
  daysBetweenIso,
  fetchRadar,
  fetchRadarItem,
  formatDecision,
  formatLastRead,
  formatRadarDate,
  type RadarItem,
  type RadarList,
  type RadarRow,
  type RadarStatus,
  type RadarTab,
} from "./radarApi";
import { radarCopy as copy } from "./radarCopy";
import { RadarDrawer } from "./RadarDrawer";
import "./radarPage.css";

export interface RadarPageProps {
  me: AdminMe;
  initialData?: RadarList;
  onOpen?: (id: number) => void;
}

function RefreshIcon({ size = 14 }: { size?: number }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
    </svg>
  );
}

function CheckIcon({ size = 16 }: { size?: number }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="m5 12 5 5 9-10" />
    </svg>
  );
}

function renderTitleText(title: string) {
  const idx = title.indexOf(" [");
  if (idx === -1) return title;
  return (
    <>
      {title.slice(0, idx)} <span>{title.slice(idx + 1)}</span>
    </>
  );
}

function renderMatchChip(row: RadarRow) {
  if (row.emailed) return <Chip tone="warn">{copy.match.emailed}</Chip>;
  if (row.matched) return <Chip tone="warn">{copy.match.matched}</Chip>;
  return <Chip tone="muted">{copy.match.noMatch}</Chip>;
}

function buildTiles(data: RadarList): KpiTileItem[] {
  const { tiles } = data;
  const waitingNote =
    tiles.waiting === 0
      ? copy.tiles.waitingClear
      : tiles.newest
        ? copy.tiles.waitingNewest(formatRadarDate(tiles.newest, false))
        : undefined;

  let nextValue: string = copy.tiles.nextNoneValue;
  let nextNote: string = copy.tiles.nextNoneNote;
  if (tiles.next) {
    const days = daysBetweenIso(data.today, tiles.next.date);
    if (days === 0) {
      nextValue = copy.tiles.nextToday;
    } else if (days === 1) {
      nextValue = copy.tiles.nextOneDay;
    } else {
      nextValue = copy.tiles.nextDays(days ?? 0);
    }
    nextNote = copy.tiles.nextNote(formatRadarDate(tiles.next.date, false), tiles.next.label);
  }

  return [
    {
      key: "waiting",
      label: copy.tiles.waitingLabel,
      value: tiles.waiting,
      tone: "neutral",
      note: waitingNote,
    },
    {
      key: "next",
      label: copy.tiles.nextLabel,
      value: nextValue,
      tone: "neutral",
      note: nextNote,
    },
    {
      key: "action",
      label: copy.tiles.actionLabel,
      value: tiles.action,
      tone: "neutral",
      note: tiles.action === 0 ? copy.tiles.actionNone : copy.tiles.actionNote,
    },
    {
      key: "published",
      label: copy.tiles.publishedLabel,
      value: tiles.published_this_month,
      tone: "neutral",
      note: copy.tiles.publishedNote,
    },
  ];
}

export function RadarPage({ me, initialData, onOpen }: RadarPageProps) {
  const canTriage = me.permissions.includes("radar.triage");
  const [tab, setTab] = useState<RadarTab>("decision");
  const [reloadCount, setReloadCount] = useState<number>(0);
  const [reply, setReply] = useState<{ tab: RadarTab; data: RadarList } | null>(
    initialData ? { tab: "decision", data: initialData } : null,
  );
  const [loading, setLoading] = useState<boolean>(!initialData);
  const [loadingMore, setLoadingMore] = useState<boolean>(false);
  const [loadError, setLoadError] = useState<boolean>(false);

  const [selectedRow, setSelectedRow] = useState<{ id: number; title: string } | null>(null);
  const [selectedItem, setSelectedItem] = useState<RadarItem | null>(null);
  const [itemLoading, setItemLoading] = useState<boolean>(false);
  const [itemError, setItemError] = useState<boolean>(false);
  const [decisionStatus, setDecisionStatus] = useState<Exclude<RadarStatus, "new"> | null>(null);

  const [checking, setChecking] = useState<boolean>(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const tabRef = useRef<RadarTab>(tab);
  tabRef.current = tab;
  const pollIntervalRef = useRef<number | null>(null);
  const toastTimerRef = useRef<number | null>(null);

  const stopPolling = useCallback(() => {
    if (pollIntervalRef.current !== null) {
      window.clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
  }, []);

  const showToast = useCallback((message: string) => {
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    setToastMessage(message);
    toastTimerRef.current = window.setTimeout(() => {
      toastTimerRef.current = null;
      setToastMessage(null);
    }, 4000);
  }, []);

  useEffect(() => {
    return () => {
      stopPolling();
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, [stopPolling]);

  useEffect(() => {
    if (initialData && tab === "decision" && reloadCount === 0) {
      setReply({ tab: "decision", data: initialData });
      setLoading(false);
      setLoadError(false);
      return;
    }
    let active = true;
    const controller = new AbortController();
    setLoading(true);
    setLoadError(false);
    fetchRadar(tab, 1, controller.signal)
      .then((next) => {
        if (!active) return;
        setReply({ tab, data: next });
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setLoadError(true);
        setLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [tab, initialData, reloadCount]);

  useEffect(() => {
    if (!selectedRow) return;
    let active = true;
    const controller = new AbortController();
    setItemLoading(true);
    setItemError(false);
    setSelectedItem(null);
    fetchRadarItem(selectedRow.id, controller.signal)
      .then((item) => {
        if (!active) return;
        setSelectedItem(item);
        setItemLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setItemError(true);
        setItemLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [selectedRow]);

  const data = reply?.tab === tab ? reply.data : null;
  const headerSource = data ?? reply?.data ?? null;
  const showTiles = tab === "decision" || tab === "action";

  async function handleCheckNow() {
    if (checking) return;
    const baselineCheckedAt = headerSource?.checked_at ?? null;
    setChecking(true);
    try {
      await checkNow();
    } catch (err) {
      setChecking(false);
      if (err instanceof AdminRequestError && err.status === 409) {
        showToast(copy.toast.alreadyChecking);
      } else {
        showToast(copy.toast.checkFailed);
      }
      return;
    }

    const startedAt = Date.now();
    stopPolling();
    pollIntervalRef.current = window.setInterval(async () => {
      const currentTab = tabRef.current;
      if (Date.now() - startedAt > 180_000) {
        stopPolling();
        setChecking(false);
        return;
      }
      try {
        const next = await fetchRadar(currentTab, 1);
        // After a change of tab the next round asks for the tab that is open then.
        if (tabRef.current === currentTab && next.checked_at !== baselineCheckedAt) {
          setReply({ tab: currentTab, data: next });
          stopPolling();
          setChecking(false);
          return;
        }
      } catch {
        // Keep polling until checked_at changes or 3 minutes elapse.
      }
      if (Date.now() - startedAt >= 180_000) {
        stopPolling();
        setChecking(false);
      }
    }, 10_000);
  }

  async function handleCopy(item: RadarItem) {
    try {
      await navigator.clipboard.writeText(item.copy_text);
      showToast(
        item.copy_text.includes(copy.noTextMarker)
          ? copy.toast.copiedNoText
          : copy.toast.copiedFull,
      );
    } catch {
      showToast(copy.toast.copyRefused);
    }
  }

  function handleDecisionSaved() {
    setDecisionStatus(null);
    setSelectedRow(null);
    setSelectedItem(null);
    setReloadCount((c) => c + 1);
    showToast(copy.toast.saved);
  }

  async function handleShowMore() {
    if (!data || loadingMore) return;
    setLoadingMore(true);
    setLoadError(false);
    try {
      const next = await fetchRadar(tab, data.page + 1);
      if (tabRef.current !== tab) return; // the reader has moved on to another tab
      setReply({
        tab,
        data: {
          ...next,
          rows: [...data.rows, ...next.rows],
        },
      });
    } catch {
      if (tabRef.current === tab) setLoadError(true);
    } finally {
      setLoadingMore(false);
    }
  }

  function renderTitleButton(row: RadarRow, isPlain = false) {
    return (
      <button
        type="button"
        data-clickable=""
        data-effect="open-radar-item"
        className={`ufa-radar-title${isPlain ? " is-plain" : ""}`}
        onClick={() => {
          onOpen?.(row.id);
          setSelectedRow({ id: row.id, title: row.title });
        }}
      >
        {renderTitleText(row.title)}
      </button>
    );
  }

  function renderTable() {
    if (!data) return null;
    if (tab === "ahead") {
      return data.ahead.length ? (
        <DataTable
          compact
          heads={copy.heads.ahead}
          rows={data.ahead.map((item) => [
            <b key="date">{formatRadarDate(item.date, true)}</b>,
            item.what,
            item.comes_from,
            item.emails.length
              ? item.emails.map((d) => formatRadarDate(d, false)).join(", ")
              : copy.dash,
          ])}
        />
      ) : (
        <div className="ufa-radar-empty">{copy.empty.ahead}</div>
      );
    }

    const showMore =
      data.rows.length < data.total ? (
        <div className="ufa-radar-more">
          <button
            type="button"
            data-clickable=""
            data-effect="load-more-radar"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            disabled={loadingMore}
            onClick={handleShowMore}
          >
            {copy.showMore}
          </button>
        </div>
      ) : null;

    if (tab === "decision") {
      return data.rows.length ? (
        <>
          <DataTable
            compact
            heads={copy.heads.decision}
            rows={data.rows.map((row) => [
              renderTitleButton(row),
              row.source_label,
              row.published ? formatRadarDate(row.published, true) : copy.dash,
              row.touches || copy.dash,
              row.date_found ? formatRadarDate(row.date_found, true) : copy.noneDate,
            ])}
          />
          {showMore}
        </>
      ) : (
        <div className="ufa-radar-empty">{copy.empty.decision}</div>
      );
    }

    if (tab === "action") {
      return data.rows.length ? (
        <>
          <DataTable
            compact
            heads={copy.heads.action}
            rows={data.rows.map((row) => [
              renderTitleButton(row),
              row.source_label,
              row.published ? formatRadarDate(row.published, true) : copy.dash,
              row.touches || copy.dash,
              row.deadline ? formatRadarDate(row.deadline, true) : copy.dash,
            ])}
          />
          {showMore}
        </>
      ) : (
        <div className="ufa-radar-empty">{copy.empty.action}</div>
      );
    }

    return data.rows.length ? (
      <>
        <DataTable
          compact
          heads={copy.heads.all}
          rows={data.rows.map((row) => [
            renderTitleButton(row, true),
            row.published ? formatRadarDate(row.published, true) : copy.dash,
            renderMatchChip(row),
            formatDecision(row),
          ])}
        />
        {showMore}
      </>
    ) : (
      <div className="ufa-radar-empty">{copy.empty.all}</div>
    );
  }

  return (
    <div className="ufa-radar-page" aria-busy={loading ? "true" : undefined}>
      <div className="ufa-radar-ph">
        <div>
          <h1 className="ufa-radar-h1">{copy.title}</h1>
          <div className="ufa-radar-sub">{copy.subtitle}</div>
        </div>
        <div className="ufa-radar-actions">
          {headerSource ? (
            <span className="ufa-radar-read">
              <RefreshIcon size={14} />
              {formatLastRead(
                headerSource.checked_at,
                headerSource.today,
                headerSource.pages_ok,
                headerSource.pages_total,
              )}
            </span>
          ) : null}
          {canTriage ? (
            <button
              type="button"
              data-clickable=""
              data-effect="check-radar-now"
              className="ufa-btn ufa-btn-o ufa-btn-s"
              disabled={checking}
              onClick={handleCheckNow}
            >
              <RefreshIcon size={14} />
              {checking ? copy.checking : copy.checkNow}
            </button>
          ) : null}
        </div>
      </div>

      {showTiles && data ? <KpiTiles columns={4} tiles={buildTiles(data)} /> : null}

      <Segmented
        value={tab}
        onChange={setTab}
        ariaLabel={copy.tabsAriaLabel}
        items={[...copy.tabs]}
      />

      {loadError ? (
        <Banner tone="neg" role="alert">
          {copy.loadError}
        </Banner>
      ) : null}

      {renderTable()}

      {selectedRow ? (
        <RadarDrawer
          item={selectedItem}
          fallbackTitle={selectedRow.title}
          loading={itemLoading}
          error={itemError}
          canTriage={canTriage}
          onClose={() => {
            setDecisionStatus(null);
            setSelectedRow(null);
            setSelectedItem(null);
          }}
          onCopy={handleCopy}
          onDecide={(status) => setDecisionStatus(status)}
        />
      ) : null}

      {selectedItem && decisionStatus ? (
        <DecisionDialog
          item={selectedItem}
          status={decisionStatus}
          today={headerSource?.today ?? ""}
          onClose={() => setDecisionStatus(null)}
          onSaved={handleDecisionSaved}
        />
      ) : null}

      {toastMessage ? (
        <div role="status" className="ufa-radar-toast">
          <CheckIcon size={16} />
          {toastMessage}
        </div>
      ) : null}
    </div>
  );
}
