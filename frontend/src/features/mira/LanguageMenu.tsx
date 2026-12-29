import { useEffect, useRef, useState } from "react";
import { MIRA_COPY } from "./copy";
import type { Lang } from "./types";

const DEVANAGARI_FONT_HREF =
  "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@500;600&display=swap";

function ensureDevanagariFont() {
  if (typeof document === "undefined") return;
  if (document.head.querySelector('link[data-mira-devanagari="1"]')) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = DEVANAGARI_FONT_HREF;
  link.setAttribute("data-mira-devanagari", "1");
  document.head.appendChild(link);
}

export interface LanguageMenuProps {
  language: Lang;
  busy?: boolean;
  staticMode?: boolean;
  defaultOpen?: boolean;
  onChange?: (language: Lang) => void;
}

export function LanguageMenu({
  language,
  busy = false,
  staticMode = false,
  defaultOpen = false,
  onChange,
}: LanguageMenuProps) {
  const [open, setOpen] = useState(defaultOpen);
  const rootRef = useRef<HTMLSpanElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const copy = MIRA_COPY[language];

  useEffect(() => {
    if (open || language === "hi") {
      ensureDevanagariFont();
    }
  }, [open, language]);

  useEffect(() => {
    if (staticMode || !open) return;
    const onPointerDown = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    window.addEventListener("keydown", onKeyDown, true);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      window.removeEventListener("keydown", onKeyDown, true);
    };
  }, [open, staticMode]);

  const currentLabel = language === "hi" ? copy.languageHindi : copy.languageEnglish;
  const select = (next: Lang) => {
    setOpen(false);
    if (next !== language && !busy) {
      onChange?.(next);
    }
    triggerRef.current?.focus();
  };

  return (
    <span className="mira-lgm" ref={rootRef}>
      <button
        ref={triggerRef}
        type="button"
        tabIndex={staticMode ? -1 : undefined}
        aria-haspopup={staticMode ? undefined : "menu"}
        aria-expanded={staticMode ? undefined : open}
        disabled={busy}
        onClick={staticMode ? undefined : () => setOpen(prev => !prev)}
      >
        {`${currentLabel} ▾`}
      </button>
      {open && (
        <span className="mira-lgo" role={staticMode ? undefined : "menu"}>
          <i
            className={language === "en" ? "mira-on" : undefined}
            role={staticMode ? undefined : "menuitem"}
            tabIndex={staticMode ? undefined : 0}
            onClick={staticMode ? undefined : () => select("en")}
            onKeyDown={
              staticMode
                ? undefined
                : e => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      select("en");
                    }
                  }
            }
          >
            {language === "en" ? `✓ ${copy.languageEnglish}` : copy.languageEnglish}
          </i>
          <i
            className={language === "hi" ? "mira-on" : undefined}
            role={staticMode ? undefined : "menuitem"}
            tabIndex={staticMode ? undefined : 0}
            onClick={staticMode ? undefined : () => select("hi")}
            onKeyDown={
              staticMode
                ? undefined
                : e => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      select("hi");
                    }
                  }
            }
          >
            {language === "hi" ? `✓ ${copy.languageHindi}` : copy.languageHindi}
          </i>
        </span>
      )}
    </span>
  );
}
