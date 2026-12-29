import { BoldText } from "./BoldText";
import { NextRow } from "./blocks/NextRow";
import { Rows } from "./blocks/Rows";
import { MIRA_COPY } from "./copy";
import { MiraRingSvg } from "./Icons";
import { useMira } from "./MiraProvider";

/** The last briefing, on Home for the rest of the day. The server decides how long. */
export function BriefingCard() {
  const { status, briefing, fromBriefing } = useMira();
  if (!status?.enabled || !status.consent?.mira || !briefing) return null;

  const copy = MIRA_COPY[status.language];
  const items = briefing.items.filter(item => item.do.kind !== "react");
  return (
    <div className="mira-shot mira-app" data-testid="mira-briefing-card">
      <div className="mira-stage">
        <section className="mira-home" aria-label={copy.briefingTitle}>
          <div className="mira-wbh">
            <MiraRingSvg />
            <div>
              <div className="mira-n">{copy.briefingTitle}</div>
              <div className="mira-d">{briefing.since}</div>
            </div>
          </div>
          <p className="mira-sayx"><BoldText text={briefing.sentence} /></p>
          <Rows style="lines" rows={briefing.rows} />
          {items.length > 0 && <NextRow style="pills" items={items} onAction={fromBriefing} />}
          {briefing.footer && <div className="mira-d2">{briefing.footer}</div>}
        </section>
      </div>
    </div>
  );
}
