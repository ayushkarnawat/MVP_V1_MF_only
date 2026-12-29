import type { RefObject } from "react";
import { BoldText } from "./BoldText";
import { CHAR_COUNT_FROM, CHAR_LIMIT, MIRA_COPY } from "./copy";
import { SendIcon, StopIcon } from "./Icons";
import type { Lang } from "./types";

export interface ComposerProps {
  language?: Lang;
  value: string;
  placeholder?: string;
  quickMode?: boolean;
  streaming?: boolean;
  staticMode?: boolean;
  inputRef?: RefObject<HTMLInputElement | null>;
  onChange: (value: string) => void;
  onSend: (text: string) => void;
  onStop?: () => void;
}

export function Composer({
  language = "en",
  value,
  placeholder,
  quickMode = false,
  streaming = false,
  staticMode = false,
  inputRef,
  onChange,
  onSend,
  onStop,
}: ComposerProps) {
  const copy = MIRA_COPY[language];
  const resolvedPlaceholder = placeholder ?? copy.askPlaceholder;

  return (
    <>
      {quickMode && (
        <div className="mira-miss">
          <BoldText text={copy.quickModeNotice} />
        </div>
      )}
      <div className="mira-cmp">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!staticMode && !streaming && value.trim()) {
              onSend(value.trim());
            }
          }}
        >
          <input
            ref={inputRef}
            value={value}
            readOnly={staticMode}
            tabIndex={staticMode ? -1 : undefined}
            maxLength={CHAR_LIMIT}
            aria-label={copy.askAriaLabel}
            placeholder={resolvedPlaceholder}
            onChange={(e) => onChange(e.target.value.slice(0, CHAR_LIMIT))}
            onKeyDown={(e) => {
              if (!staticMode && e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                if (!streaming && value.trim()) {
                  onSend(value.trim());
                }
              }
            }}
          />
          {value.length >= CHAR_COUNT_FROM && (
            <span className="mira-d" aria-live="polite">
              {value.length}/{CHAR_LIMIT}
            </span>
          )}
          {streaming ? (
            <button
              className="mira-send"
              type="button"
              aria-label={copy.stopAriaLabel}
              onClick={onStop}
            >
              <StopIcon />
            </button>
          ) : (
            <button
              className="mira-send"
              type={staticMode ? "button" : "submit"}
              tabIndex={staticMode ? -1 : undefined}
              aria-label={copy.sendAriaLabel}
            >
              <SendIcon />
            </button>
          )}
        </form>
      </div>
    </>
  );
}
