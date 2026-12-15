import { useEffect, useId, useRef, type KeyboardEvent, type ReactNode } from "react";
import "./adminUi.css";

export interface DrawerProps {
  title: string;
  onClose: () => void;
  children: ReactNode;
  closeLabel?: string;
  testId?: string;
}

export function Drawer({
  title,
  onClose,
  children,
  closeLabel = "Close",
  testId,
}: DrawerProps) {
  const titleId = useId();
  const prevFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    prevFocusRef.current = document.activeElement as HTMLElement | null;
    return () => {
      prevFocusRef.current?.focus?.();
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
      <div className="ufa-ov" aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className="ufa-drw"
        data-testid={testId}
        onKeyDown={handleKeyDown}
      >
        <div className="ufa-drw-head">
          <h2 id={titleId} className="ufa-h2">
            {title}
          </h2>
          <button
            type="button"
            className="ufa-drawer-close"
            aria-label={closeLabel}
            data-clickable=""
            data-effect="close-drawer"
            onClick={onClose}
          >
            <svg
              viewBox="0 0 24 24"
              width="18"
              height="18"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M6 6l12 12M18 6 6 18" />
            </svg>
          </button>
        </div>
        {children}
      </div>
    </>
  );
}
