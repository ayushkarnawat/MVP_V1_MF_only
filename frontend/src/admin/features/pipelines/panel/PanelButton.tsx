import type { ReactNode } from "react";
import "./panel.css";

export interface PanelButtonProps {
  primary?: boolean;
  onClick: () => void;
  disabled?: boolean;
  effect?: string;
  testId?: string;
  children: ReactNode;
}

export function PanelButton({ primary, onClick, disabled, effect, testId, children }: PanelButtonProps) {
  return (
    <button
      type="button"
      data-clickable=""
      data-effect={effect ?? "panel-action"}
      onClick={onClick}
      disabled={disabled}
      data-testid={testId}
      className={primary ? "amc-pb amc-pb-primary" : "amc-pb"}
    >
      {children}
    </button>
  );
}
