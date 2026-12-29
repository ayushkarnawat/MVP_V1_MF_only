import type { ToastItem } from "./types";

export function Toast({ toast }: { toast: ToastItem | null }) {
  if (!toast) return null;
  return (
    <div className="mira-toast" role="status">
      <b>{toast.text}</b>
      {toast.onUndo && (
        <button type="button" onClick={toast.onUndo}>
          Undo
        </button>
      )}
    </div>
  );
}
