import { BoldText } from "./BoldText";
import { NextRow } from "./blocks/NextRow";
import { Rows } from "./blocks/Rows";
import { MIRA_COPY } from "./copy";
import { MiraRingSvg } from "./Icons";
import { maskMoney } from "./lives/mask";
import { useMira } from "./MiraProvider";

/** The last briefing, on Home for the rest of the day. The server decides how long. */
export function BriefingCard({ hidden = false }: { hidden?: boolean } = {}) {
  const { status, briefing, fromBriefing } = useMira();
  if (!status?.enabled || !status.consent?.mira || !briefing) return null;

  const copy = MIRA_COPY[status.language];
  const items = briefing.items.filter(item => item.do.kind !== "react");
  const rows = hidden
    ? briefing.rows.map(r => ({
        ...r,
        label: maskMoney(r.label, true),
        ...(r.value !== undefined ? { value: maskMoney(r.value, true) } : {}),
        ...(r.sub !== undefined ? { sub: maskMoney(r.sub, true) } : {}),
      }))
    : briefing.rows;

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
          <p className="mira-sayx"><BoldText text={maskMoney(briefing.sentence, hidden)} /></p>
          <Rows style="lines" rows={rows} />
          {items.length > 0 && <NextRow style="pills" items={items} onAction={fromBriefing} />}
          {briefing.footer && <div className="mira-d2">{maskMoney(briefing.footer, hidden)}</div>}
        </section>
      </div>
    </div>
  );
}
