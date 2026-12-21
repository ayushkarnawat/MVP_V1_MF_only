import { Link } from "react-router";
import type { NeedLine } from "../../lib/adminTypes";
import { Chip } from "../../components/Chip";
import { todayCopy as copy } from "./todayCopy";

interface NeedsAPersonProps {
  count: number;
  lines: NeedLine[];
}

function renderNeedText(text: string) {
  const match = text.match(/(moved_to:\S+)/);
  if (!match || match.index === undefined) return text;
  const before = text.slice(0, match.index);
  const token = match[1];
  const after = text.slice(match.index + token.length);
  return (
    <>
      {before}
      <span className="ufa-today-mono">{token}</span>
      {after}
    </>
  );
}

// A line like "Debt files read without a rating column: 31 houses (A, B, C, ...)" lists every house;
// keep the count in the row and fold the names away so the card stays readable.
const LONG_LIST = /^(.*?) \(([^()]+)\)$/;
function renderLine(text: string) {
  const match = text.match(LONG_LIST);
  const names = match ? match[2].split(", ") : [];
  if (!match || names.length <= 3) return renderNeedText(text);
  return (
    <span>
      {renderNeedText(match[1])}
      <details className="ufa-today-more" data-testid="mf-ad-today-need-more">
        <summary>{copy.NEW_showAll(names.length)}</summary>
        <span>{names.join(", ")}</span>
      </details>
    </span>
  );
}

function isDebtKind(kindLabel: string): boolean {
  return (copy.debtKinds as readonly string[]).includes(kindLabel);
}

export function NeedsAPerson({ count, lines }: NeedsAPersonProps) {
  return (
    <section className="ufa-today-card">
      <div className="ufa-today-card-head">
        <h3 className="ufa-today-h3">{copy.needsAPerson}</h3>
        <Chip tone={count > 0 ? "warn" : "muted"}>{copy.openCount(count)}</Chip>
      </div>
      {lines.length === 0 ? (
        <div className="ufa-today-empty">{copy.NEW_noNeeds}</div>
      ) : (
        <div>
          {lines.map((line, index) => (
            <div
              key={`${line.kind_label}-${index}`}
              className="ufa-today-need-row"
              data-testid={
                isDebtKind(line.kind_label)
                  ? "debt-admin-today-line"
                  : "mf-ad-today-need"
              }
            >
              <span className="ufa-today-need-left">
                <Chip tone={line.tone}>{line.kind_label}</Chip>
                <span>{renderLine(line.text)}</span>
              </span>
              <Link
                className="ufa-today-link"
                to={line.link}
                data-testid="mf-ad-today-need-link"
              >
                {line.link_label}
              </Link>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
