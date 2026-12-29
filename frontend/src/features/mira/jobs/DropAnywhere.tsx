import { useEffect, useState } from "react";
import { MIRA_COPY } from "../copy";
import type { Lang } from "../types";

export const MAX_MIRA_FILES = 20;
export const MAX_MIRA_FILE_BYTES = 20 * 1024 * 1024;

export interface DropAnywhereProps {
  enabled: boolean;
  language?: Lang;
  onFiles: (files: File[]) => void;
  onError?: (message: string) => void;
}

function isPageDropTarget(target: EventTarget | null): boolean {
  if (!(target instanceof Element)) return false;
  return Boolean(
    target.closest('[data-testid="mf-vault-drop"], [data-drop-zone], .mira-no-drop'),
  );
}

/**
 * Listens for file drops anywhere on the window while Mira is open.
 * Drops inside page-owned drop areas stay theirs.
 */
export function DropAnywhere({
  enabled,
  language = "en",
  onFiles,
  onError,
}: DropAnywhereProps) {
  const copy = MIRA_COPY[language];
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    if (!enabled) {
      setDragging(false);
      return;
    }

    const onDragOver = (e: DragEvent) => {
      if (e.defaultPrevented || isPageDropTarget(e.target)) return;
      if (!e.dataTransfer?.types?.includes("Files")) return;
      e.preventDefault();
      setDragging(true);
    };

    const onDragLeave = (e: DragEvent) => {
      if (e.relatedTarget === null) {
        setDragging(false);
      }
    };

    const onDrop = (e: DragEvent) => {
      setDragging(false);
      if (e.defaultPrevented || isPageDropTarget(e.target)) return;
      const files = Array.from(e.dataTransfer?.files ?? []);
      if (files.length === 0) return;
      e.preventDefault();
      if (files.length > MAX_MIRA_FILES) {
        onError?.(copy.maxFilesError);
        return;
      }
      if (files.some(f => f.size > MAX_MIRA_FILE_BYTES)) {
        onError?.(copy.maxFileSizeError);
        return;
      }
      onFiles(files);
    };

    window.addEventListener("dragover", onDragOver);
    window.addEventListener("dragleave", onDragLeave);
    window.addEventListener("drop", onDrop);
    return () => {
      window.removeEventListener("dragover", onDragOver);
      window.removeEventListener("dragleave", onDragLeave);
      window.removeEventListener("drop", onDrop);
    };
  }, [enabled, copy.maxFilesError, copy.maxFileSizeError, onFiles, onError]);

  if (!enabled || !dragging) return null;

  return (
    <div className="mira-toast" role="status" aria-live="polite">
      <b>{copy.dropAnywhereHint}</b>
    </div>
  );
}
