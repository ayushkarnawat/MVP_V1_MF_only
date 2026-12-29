import { useState } from "react";
import { MIRA_COPY } from "./copy";
import type { Do, Lang, Next } from "./types";

export interface MemoryItem {
  id: string;
  label: string;
  sub?: string;
  actions: Next[];
}

export interface KnowsAboutYouProps {
  items: MemoryItem[];
  footer?: string;
  language?: Lang;
  staticMode?: boolean;
  onReact?: (id: string, value: string) => void;
  onToast?: (text: string, onUndo?: () => void) => void;
  onAction?: (d: Do) => void;
}

export function KnowsAboutYou({
  items,
  footer,
  language = "en",
  staticMode = false,
  onReact,
  onToast,
  onAction,
}: KnowsAboutYouProps) {
  const copy = MIRA_COPY[language];
  const [hiddenIds, setHiddenIds] = useState<string[]>([]);

  const visibleItems = items.filter(item => !hiddenIds.includes(item.id));

  const handlePress = (item: MemoryItem, d: Do) => {
    if (d.kind === "react") {
      onReact?.(item.id, d.value);
      if (d.value === "forget") {
        setHiddenIds(prev => [...prev, item.id]);
        onToast?.(copy.memoryForgottenToast, () => {
          setHiddenIds(prev => prev.filter(id => id !== item.id));
        });
      } else if (d.value === "change") {
        onToast?.(copy.memoryUpdatedToast, () => {});
      } else {
        onToast?.(copy.memoryConfirmedToast, () => {});
      }
      return;
    }
    onAction?.(d);
  };

  return (
    <div className="mira-aa">
      {visibleItems.map(item => (
        <div key={item.id} className="mira-sg">
          <b>{item.label}</b>
          {item.sub && <p>{item.sub}</p>}
          {item.actions.length > 0 && (
            <div className="mira-lgb">
              {item.actions.map((action, j) => (
                <button
                  key={j}
                  className={action.primary ? "mira-pl mira-s" : "mira-pl"}
                  type="button"
                  tabIndex={staticMode ? -1 : undefined}
                  onClick={() => handlePress(item, action.do)}
                >
                  {action.label}
                </button>
              ))}
            </div>
          )}
        </div>
      ))}
      {footer && (
        <div className="mira-foot">
          <span className="mira-chk">{footer}</span>
        </div>
      )}
    </div>
  );
}
