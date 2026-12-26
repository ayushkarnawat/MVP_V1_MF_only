import { Banner } from "../../ui/Banner";
import { Drawer } from "../../ui/Drawer";
import { formatRadarDate, type RadarItem, type RadarStatus } from "./radarApi";
import { radarCopy as copy } from "./radarCopy";

export interface RadarDrawerProps {
  item: RadarItem | null;
  fallbackTitle: string;
  loading?: boolean;
  error?: boolean;
  canTriage: boolean;
  onClose: () => void;
  onCopy: (item: RadarItem) => void;
  onDecide: (status: Exclude<RadarStatus, "new">) => void;
}

function formatDecidedLine(item: RadarItem): string | null {
  if (item.status === "new" && !item.decided_by) return null;
  const who = item.decided_by ?? "";
  const notePart = item.note?.trim() ? `: ${item.note.trim()}` : "";
  if (item.status === "action" && item.deadline) {
    return `${copy.drawer.decidedWithDeadline(formatRadarDate(item.deadline, true), who)}${notePart}`;
  }
  const label = copy.decision.labels[item.status];
  const when = item.decided_at ? formatRadarDate(item.decided_at, true) : "";
  return `${copy.drawer.decidedOnDate(label, who, when)}${notePart}`;
}

export function RadarDrawer({
  item,
  fallbackTitle,
  loading = false,
  error = false,
  canTriage,
  onClose,
  onCopy,
  onDecide,
}: RadarDrawerProps) {
  const metaParts = item
    ? [
        item.source_label,
        item.published ? formatRadarDate(item.published, true) : null,
        item.pages != null && item.pages > 0
          ? item.pages === 1
            ? copy.drawer.onePage
            : copy.drawer.pages(item.pages)
          : null,
      ].filter(Boolean)
    : [];

  const needsText = item ? item.areas.map((a) => a.needs).filter(Boolean).join("; ") : "";
  const linkUrl = item ? (item.pdf_url ?? item.page_url) : "";
  const linkLabel = item?.pdf_url ? copy.drawer.openPdf : copy.drawer.openPage;
  const safeHref = linkUrl.startsWith("https://") ? linkUrl : null;
  const decidedLine = item ? formatDecidedLine(item) : null;

  return (
    <div className="ufa-radar-item">
      <Drawer title={item?.title ?? fallbackTitle} onClose={onClose}>
        {error ? (
          <Banner tone="neg" role="alert">
            {copy.drawer.loadError}
          </Banner>
        ) : null}

        {loading && !item ? <div className="ufa-radar-meta" /> : null}

        {item ? (
          <>
            <div className="ufa-radar-meta">{metaParts.join(" · ")}</div>

            <div>
              <div className="ufa-eyebrow">{copy.drawer.datesEyebrow}</div>
              {item.dates.length > 0 ? (
                item.dates.map((d, i) => (
                  <div key={`${d.date}-${i}`} className="ufa-radar-date">
                    <span>{`“${d.quote}”`}</span>
                    <b>{formatRadarDate(d.date, true)}</b>
                  </div>
                ))
              ) : (
                <div className="ufa-radar-text">{copy.drawer.noDates}</div>
              )}
            </div>

            {item.words.length > 0 ? (
              <div>
                <div className="ufa-eyebrow">{copy.drawer.wordsEyebrow}</div>
                <div className="ufa-radar-text">{item.words.join(", ")}</div>
              </div>
            ) : null}

            <div>
              <div className="ufa-eyebrow">{copy.drawer.areasEyebrow}</div>
              {item.areas.length > 0 ? (
                item.areas.map((area, i) => (
                  <div key={`${area.touches}-${i}`} style={i > 0 ? { marginTop: 8 } : undefined}>
                    <div className="ufa-radar-text">{area.touches}</div>
                    {area.paths.length > 0 ? (
                      <div className="ufa-radar-paths">{area.paths.join(" · ")}</div>
                    ) : null}
                  </div>
                ))
              ) : (
                <div className="ufa-radar-text">{copy.drawer.noAreas}</div>
              )}
            </div>

            {item.areas.length > 0 && needsText ? (
              <div>
                <div className="ufa-eyebrow">{copy.drawer.needsEyebrow}</div>
                <div className="ufa-radar-text">{needsText}</div>
              </div>
            ) : null}

            {safeHref ? (
              <a
                className="ufa-radar-link"
                href={safeHref}
                target="_blank"
                rel="noopener noreferrer"
              >
                {linkLabel}
              </a>
            ) : null}

            {decidedLine ? (
              <div className="ufa-radar-meta" style={{ marginTop: 0 }}>
                {decidedLine}
              </div>
            ) : null}

            <div className="ufa-radar-btns">
              <button
                type="button"
                data-clickable=""
                data-effect="copy-radar-item"
                className="ufa-btn"
                onClick={() => onCopy(item)}
              >
                {copy.drawer.copyForClaude}
              </button>
              {canTriage ? (
                <>
                  <button
                    type="button"
                    data-clickable=""
                    data-effect={
                      item.status === "action" ? "decide-radar-done" : "decide-radar-action"
                    }
                    className="ufa-btn ufa-btn-o"
                    onClick={() => onDecide(item.status === "action" ? "done" : "action")}
                  >
                    {item.status === "action" ? copy.drawer.done : copy.drawer.actionNeeded}
                  </button>
                  <button
                    type="button"
                    data-clickable=""
                    data-effect="decide-radar-noted"
                    className="ufa-btn ufa-btn-o"
                    onClick={() => onDecide("noted")}
                  >
                    {copy.drawer.noted}
                  </button>
                  <button
                    type="button"
                    data-clickable=""
                    data-effect="decide-radar-not-relevant"
                    className="ufa-btn ufa-btn-o"
                    onClick={() => onDecide("not_relevant")}
                  >
                    {copy.drawer.notRelevant}
                  </button>
                </>
              ) : null}
            </div>
          </>
        ) : null}
      </Drawer>
    </div>
  );
}
