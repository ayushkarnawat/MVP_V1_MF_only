import { BoldText } from "./BoldText";
import { NextRow } from "./blocks/NextRow";
import { Rows } from "./blocks/Rows";
import { MIRA_COPY } from "./copy";
import { MiraRingSvg } from "./Icons";
import { useMira } from "./MiraProvider";
import type { Do } from "./types";

export function BriefingCard() {
  const { status, briefing, openMira } = useMira();

  if (!status?.enabled || !status.consent?.mira || !briefing) {
    return null;
  }

  const copy = MIRA_COPY[status.language ?? "en"];
  const handleAction = (d: Do) => {
    if (d.kind === "ask") {
      openMira({ ask: d.text });
    } else if (d.kind === "focus") {
      openMira();
    } else if (d.kind === "open") {
      openMira({ page: { route: d.href, card: d.card } });
    }
  };

  const cardItems = briefing.items.filter(item => item.do.kind !== "react");

  return (
    <div className="mira-shot" data-testid="mira-briefing-card">
      <div className="mira-sg">
        <div className="mira-wbh">
          <MiraRingSvg />
          <div>
            <div className="mira-n">{copy.briefingTitle}</div>
            <div className="mira-d">{briefing.since}</div>
          </div>
        </div>
        <p className="mira-sayx">
          <BoldText text={briefing.sentence} />
        </p>
        <Rows style="lines" rows={briefing.rows} />
        {cardItems.length > 0 && <NextRow style="pills" items={cardItems} onAction={handleAction} />}
        {briefing.footer && <div className="mira-d2">{briefing.footer}</div>}
      </div>
    </div>
  );
}
