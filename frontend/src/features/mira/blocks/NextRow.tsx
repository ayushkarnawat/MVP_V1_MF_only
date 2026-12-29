import type { Do, Next } from "../types";

export function NextRow({
  style,
  check,
  items,
  staticMode = false,
  onAction,
}: {
  style: "foot" | "pills";
  check?: string;
  items: Next[];
  staticMode?: boolean;
  onAction?: (d: Do, label?: string) => void;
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
          onClick={() => onAction?.(item.do, item.label)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
