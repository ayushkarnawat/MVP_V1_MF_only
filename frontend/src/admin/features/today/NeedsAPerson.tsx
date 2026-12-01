import { Link } from "react-router";
import type { NeedLine } from "../../lib/adminTypes";
import { Chip } from "../../components/Chip";
import { todayCopy as copy } from "./todayCopy";

interface NeedsAPersonProps {
  count: number;
  lines: NeedLine[];
}

export function NeedsAPerson({ count, lines }: NeedsAPersonProps) {
  return (
    <section className="ad-today-card">
      <div className="ad-today-card-head">
        <h3 className="ad-today-h3">{copy.needsAPerson}</h3>
        <Chip tone={count > 0 ? "warn" : "muted"}>{copy.openCount(count)}</Chip>
      </div>
      {lines.length === 0 ? (
        <div className="ad-today-empty">{copy.NEW_noNeeds}</div>
      ) : (
        <div>
          {lines.map((line, index) => (
            <div
              key={`${line.kind_label}-${index}`}
              className="ad-today-need-row"
              data-testid="mf-ad-today-need"
            >
              <span className="ad-today-need-left">
                <Chip tone={line.tone}>{line.kind_label}</Chip>
                <span>{line.text}</span>
              </span>
              <Link
                className="ad-today-link"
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
