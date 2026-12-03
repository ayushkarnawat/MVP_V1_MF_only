import { useEffect, useId, type KeyboardEvent } from "react";
import type { ContentRow } from "./contentApi";
import { contentCopy as copy } from "./contentCopy";
import "./contentPage.css";

export interface TemplatePreviewProps {
  item: ContentRow;
  bodyText: string;
  onClose: () => void;
}

export function TemplatePreview({ item, bodyText, onClose }: TemplatePreviewProps) {
  const titleId = useId();

  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    return () => {
      prev?.focus?.();
    };
  }, []);

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
    }
  }

  return (
    <>
      <div className="ad-c-ov" aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="ad-c-dlg"
        onKeyDown={handleKeyDown}
      >
        <h2 id={titleId} className="ad-h2">
          {item.label} · {item.version_label}
        </h2>
        <div className="ad-c-note">{bodyText}</div>
        <div className="ad-c-dlg-actions">
          <button
            type="button"
            className="ad-btn ad-btn-o ad-btn-s"
            data-clickable=""
            data-effect="close-content-preview"
            onClick={onClose}
          >
            {copy.NEW_cancel}
          </button>
        </div>
      </div>
    </>
  );
}
