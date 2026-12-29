import type { Do, Next } from "../types";

export function Missing({
  title,
  text,
  action,
  onAction,
}: {
  title: string;
  text: string;
  action?: Next;
  onAction?: (d: Do) => void;
}) {
  return (
    <>
      <div className="mira-miss">
        <b>{title}</b>
        {text}
      </div>
      {action && (
        <div className="mira-lgb">
          <button
            className={action.primary ? "mira-pl mira-s" : "mira-pl"}
            type="button"
            onClick={() => onAction?.(action.do)}
          >
            {action.label}
          </button>
        </div>
      )}
    </>
  );
}
