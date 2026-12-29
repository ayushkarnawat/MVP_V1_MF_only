import type { Do, Next } from "../types";

export function NextRow({
  style,
  check,
  items,
  staticMode = false,
  onAction,
  isActionDisabled,
}: {
  style: "foot" | "pills";
  check?: string;
  items: Next[];
  staticMode?: boolean;
  onAction?: (d: Do, label?: string) => void;
  isActionDisabled?: (d: Do) => boolean;
}) {
  return (
    <div className={style === "foot" ? "mira-foot" : "mira-lgb"}>
      {style === "foot" && check && <span className="mira-chk">{check}</span>}
      {items.map((item, i) => (
        <button
          key={i}
          className={item.primary ? "mira-pl mira-s" : "mira-pl"}
          type="button"
          tabIndex={staticMode ? -1 : undefined}
          disabled={isActionDisabled?.(item.do)}
          onClick={() => onAction?.(item.do, item.label)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
