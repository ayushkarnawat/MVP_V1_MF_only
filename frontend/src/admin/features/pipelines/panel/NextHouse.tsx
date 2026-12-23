import { PanelButton } from "./PanelButton";
import {
  nextCardHintText,
  nextCardSubtitle,
  nextCardTitle,
  notOutYetLabel,
  nowTag,
  openPageLabel,
  whatToPickHeading,
} from "./copy/U1";
import type { DueItem } from "./types";
import "./panel.css";

export interface NextHouseProps {
  item: DueItem;
  onOpenPage: (item: DueItem) => void;
  onNotOutYet: (item: DueItem) => void;
}

export function NextHouse({ item, onOpenPage, onNotOutYet }: NextHouseProps) {
  const subtitle = nextCardSubtitle(item.last_month_files.length, item.saved_at);
  const hintText = nextCardHintText(item.hint.pick, item.hint.avoid);

  return (
    <div className="amc-sec amc-sec-act" data-testid="amc-next">
      <div className="amc-next-head">
        <div className="amc-next-title">{nextCardTitle(item.short_name, item.kind)}</div>
        <span className="amc-tag">{nowTag}</span>
      </div>
      {subtitle ? <div className="amc-mu2 amc-next-sub">{subtitle}</div> : null}
      <div className="amc-hint">
        <b className="amc-hint-title">{whatToPickHeading}</b>
        <br />
        {hintText}
      </div>
      <div className="amc-next-actions">
        <PanelButton primary onClick={() => onOpenPage(item)} effect="open-page" testId="amc-next-open">
          {openPageLabel}
        </PanelButton>
        <PanelButton onClick={() => onNotOutYet(item)} effect="mark-not-out" testId="amc-next-notout">
          {notOutYetLabel}
        </PanelButton>
      </div>
    </div>
  );
}
