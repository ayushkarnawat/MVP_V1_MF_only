import type { ReactNode } from "react";
import { brandMark } from "./copy/U1";
import "./panel.css";

export interface PanelShellProps {
  title: string;
  badge?: string;
  children: ReactNode;
}

export function PanelShell({ title, badge, children }: PanelShellProps) {
  return (
    <div className="amc-panel" data-testid="amc-panel">
      <div className="amc-eh">
        <b className="amc-eh-mark">{brandMark}</b>
        <span className="amc-eh-title">{title}</span>
        {badge ? <span className="amc-env">{badge}</span> : null}
      </div>
      {children}
    </div>
  );
}
