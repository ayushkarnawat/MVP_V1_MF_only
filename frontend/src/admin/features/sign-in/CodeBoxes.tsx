import { useEffect, useRef } from "react";
import type { ClipboardEvent, KeyboardEvent } from "react";
import { signInCopy as copy } from "./signInCopy";

interface CodeBoxesProps {
  digits: string[];
  disabled: boolean;
  hasError: boolean;
  focusTrigger: number;
  onChange: (nextDigits: string[]) => void;
  onSubmit: () => void;
}

export function CodeBoxes({ digits, disabled, hasError, focusTrigger, onChange, onSubmit }: CodeBoxesProps) {
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  useEffect(() => {
    if (disabled) return;
    const firstEmpty = digits.findIndex((d) => d === "");
    const targetIndex = firstEmpty === -1 ? 0 : firstEmpty;
    inputRefs.current[targetIndex]?.focus();
  }, [focusTrigger, disabled]);

  function handleChange(index: number, raw: string) {
    if (disabled) return;
    const clean = raw.replace(/\D/g, "");
    if (clean.length > 1) {
      const next = [...digits];
      for (let i = 0; i < 6; i += 1) {
        next[i] = clean[i] ?? "";
      }
      onChange(next);
      const nextFocus = Math.min(clean.length, 5);
      inputRefs.current[nextFocus]?.focus();
      return;
    }

    const next = [...digits];
    next[index] = clean;
    onChange(next);

    if (clean.length === 1 && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handleKeyDown(index: number, event: KeyboardEvent<HTMLInputElement>) {
    if (disabled) return;
    if (event.key === "Backspace" && digits[index] === "" && index > 0) {
      event.preventDefault();
      inputRefs.current[index - 1]?.focus();
    } else if (event.key === "Enter") {
      event.preventDefault();
      onSubmit();
    } else if (event.key === "ArrowLeft" && index > 0) {
      event.preventDefault();
      inputRefs.current[index - 1]?.focus();
    } else if (event.key === "ArrowRight" && index < 5) {
      event.preventDefault();
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handlePaste(event: ClipboardEvent<HTMLInputElement>) {
    if (disabled) return;
    const text = event.clipboardData?.getData("text") ?? "";
    const clean = text.replace(/\D/g, "").slice(0, 6);
    if (!clean) return;
    event.preventDefault();
    const next = ["", "", "", "", "", ""];
    for (let i = 0; i < clean.length; i += 1) {
      next[i] = clean[i];
    }
    onChange(next);
    const nextFocus = Math.min(clean.length, 5);
    inputRefs.current[nextFocus]?.focus();
  }

  return (
    <div className="ufa-signin-boxes">
      {digits.map((digit, index) => (
        <input
          key={index}
          ref={(el) => {
            inputRefs.current[index] = el;
          }}
          type="text"
          inputMode="numeric"
          maxLength={1}
          autoComplete={index === 0 ? "one-time-code" : "off"}
          aria-label={copy.NEW_digitLabel(index + 1)}
          data-testid="mf-ad-signin-code-box"
          data-error={hasError ? "true" : undefined}
          className="ufa-signin-box"
          value={digit}
          disabled={disabled}
          onChange={(e) => handleChange(index, e.target.value)}
          onKeyDown={(e) => handleKeyDown(index, e)}
          onPaste={handlePaste}
        />
      ))}
    </div>
  );
}
