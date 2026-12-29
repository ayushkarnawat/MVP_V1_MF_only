import { useRef } from "react";
import { BoldText } from "./BoldText";
import { NextRow } from "./blocks/NextRow";
import { Rows } from "./blocks/Rows";
import { MIRA_COPY } from "./copy";
import { CloseIcon, MiraRingSvg } from "./Icons";
import type { Briefing, Do, Lang } from "./types";

export interface BriefingPopupProps {
  briefing: Briefing;
  language?: Lang;
  staticMode?: boolean;
  noWrap?: boolean;
  pillsMarginTop?: number;
  onAction?: (d: Do) => void;
  onClose?: () => void;
}

export function BriefingPopup({
  briefing,
  language = "en",
  staticMode = false,
  noWrap = false,
  pillsMarginTop,
  onAction,
  onClose,
}: BriefingPopupProps) {
  const copy = MIRA_COPY[language];
  const actedRef = useRef(false);
  const closeHidden = staticMode ? { tabIndex: -1, "aria-hidden": true as const } : { "aria-label": copy.closePopupAriaLabel };

  const handleAction = (d: Do) => {
    if (actedRef.current) return;
    actedRef.current = true;
    onAction?.(d);
  };

  return (
    <div className={noWrap ? "mira-wb1 mira-nw" : "mira-wb1"} role={staticMode ? undefined : "status"}>
      <div className="mira-wbh">
        <MiraRingSvg />
        <div>
          <div className="mira-n">{copy.briefingTitle}</div>
          <div className="mira-d">{briefing.since}</div>
        </div>
        <button className="mira-ib" type="button" onClick={onClose} {...closeHidden}>
          <CloseIcon />
        </button>
      </div>
      <p className="mira-sayx">
        <BoldText text={briefing.sentence} />
      </p>
      <Rows style="lines" rows={briefing.rows} staticMode={staticMode} />
      {pillsMarginTop !== undefined ? (
        <div className="mira-lgb" style={{ marginTop: pillsMarginTop }}>
          {briefing.items.map((item, i) => (
            <button
              key={i}
              className={item.primary ? "mira-pl mira-s" : "mira-pl"}
              type="button"
              tabIndex={staticMode ? -1 : undefined}
              onClick={() => handleAction(item.do)}
            >
              {item.label}
            </button>
          ))}
        </div>
      ) : (
        <NextRow style="pills" items={briefing.items} staticMode={staticMode} onAction={handleAction} />
      )}
      <div className="mira-d2">{briefing.footer}</div>
    </div>
  );
}
