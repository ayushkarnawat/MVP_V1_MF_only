import { MIRA_COPY } from "./copy";
import type { Lang } from "./types";
import type { ToastItem } from "./uiTypes";

export function Toast({ toast, language = "en" }: { toast: ToastItem | null; language?: Lang }) {
  if (!toast) return null;
  return (
    <div className="mira-toast" role="status">
      <b>{toast.text}</b>
      {toast.onUndo && (
        <button type="button" onClick={toast.onUndo}>
          {MIRA_COPY[language].undo}
        </button>
      )}
    </div>
  );
}
