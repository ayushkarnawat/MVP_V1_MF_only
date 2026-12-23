import { PanelButton } from "./PanelButton";
import { noticeCopy, type NoticeKind } from "./copy/U4";
import "./panel.css";
import "./problems.css";

export interface PanelNoticeProps {
  kind: NoticeKind;
  house?: string;
  fileCount?: number;
  onAction: () => void;
  onDecline?: () => void;
}

export function PanelNotice({ kind, house, fileCount, onAction, onDecline }: PanelNoticeProps) {
  const copy = noticeCopy(kind, house, fileCount);

  return (
    <div className="amc-sec" role="status" data-testid="amc-notice">
      <div className="amc-hint amc-hint-flush">{copy.text}</div>
      {copy.actionLabel ? (
        <div className="amc-next-actions">
          <PanelButton primary effect="notice-action" testId="amc-notice-action" onClick={onAction}>
            {copy.actionLabel}
          </PanelButton>
          {copy.declineLabel && onDecline ? (
            <PanelButton effect="notice-decline" onClick={onDecline}>
              {copy.declineLabel}
            </PanelButton>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
