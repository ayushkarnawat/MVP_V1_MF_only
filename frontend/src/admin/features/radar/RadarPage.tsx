import { useEffect, useState } from "react";
import { Chip } from "../../components/Chip";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { Segmented } from "../../ui/Segmented";
import {
  daysBetweenIso,
  fetchRadar,
  formatDecision,
  formatLastRead,
  formatRadarDate,
  type RadarList,
  type RadarRow,
  type RadarTab,
} from "./radarApi";
import { radarCopy as copy } from "./radarCopy";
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

export function RadarPage({ me: _me, initialData, onOpen }: RadarPageProps) {
  const [tab, setTab] = useState<RadarTab>("decision");
  const [reply, setReply] = useState<{ tab: RadarTab; data: RadarList } | null>(
    initialData ? { tab: "decision", data: initialData } : null,
  );
  const [loading, setLoading] = useState<boolean>(!initialData);
  const [loadingMore, setLoadingMore] = useState<boolean>(false);
  const [loadError, setLoadError] = useState<boolean>(false);

  useEffect(() => {
    if (initialData && tab === "decision") {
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
  }, [tab, initialData]);

  const data = reply?.tab === tab ? reply.data : null;
  const headerSource = data ?? reply?.data ?? null;
  const showTiles = tab === "decision" || tab === "action";

  async function handleShowMore() {
    if (!data || loadingMore) return;
    setLoadingMore(true);
    setLoadError(false);
    try {
      const next = await fetchRadar(tab, data.page + 1);
      setReply({
        tab,
        data: {
          ...next,
          rows: [...data.rows, ...next.rows],
        },
      });
    } catch {
      setLoadError(true);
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
        onClick={() => onOpen?.(row.id)}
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

    if (tab === "decision") {
      return data.rows.length ? (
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
      ) : (
        <div className="ufa-radar-empty">{copy.empty.decision}</div>
      );
    }

    if (tab === "action") {
      return data.rows.length ? (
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
        {data.rows.length < data.total ? (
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
        ) : null}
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
    </div>
  );
}
