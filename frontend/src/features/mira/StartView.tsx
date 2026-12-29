import { MIRA_COPY } from "./copy";
import type { Briefing, Lang, Row } from "./types";

export interface StartViewProps {
  language?: Lang;
  userName?: string;
  briefing?: Briefing | null;
  suggestions?: readonly string[];
  staticMode?: boolean;
  onAsk: (text: string) => void;
  onBriefingRow?: (row: Row) => void;
}

export function StartView({
  language = "en",
  userName = "there",
  briefing,
  suggestions,
  staticMode = false,
  onAsk,
  onBriefingRow,
}: StartViewProps) {
  const copy = MIRA_COPY[language];
  const items = suggestions ?? copy.defaultSuggestions;
  const greeting = copy.greeting.replace("{name}", userName);
  const tabProp = staticMode ? { tabIndex: -1 } : {};

  return (
    <>
      <div className="mira-hi">{greeting}</div>
      {briefing && (
        <div className="mira-wk">
          <h5>{`${copy.weekTitle}, ${briefing.since}`}</h5>
          {briefing.rows.map((row, index) => (
            <button
              key={index}
              type="button"
              {...tabProp}
              onClick={() => onBriefingRow?.(row)}
            >
              <i className={row.warn ? "mira-w" : ""}></i>
              <span>
                <b>{row.label}</b>
                {row.sub && <small>{row.sub}</small>}
              </span>
            </button>
          ))}
        </div>
      )}
      <h5>{copy.askAboutPage}</h5>
      <div className="mira-sg">
        {items.map((text, index) => (
          <button key={index} type="button" {...tabProp} onClick={() => onAsk(text)}>
            {text}
          </button>
        ))}
      </div>
    </>
  );
}
