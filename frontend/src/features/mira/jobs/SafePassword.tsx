import { useEffect, useRef, useState, type FormEvent } from "react";
import { MIRA_COPY } from "../copy";
import type { Lang } from "../types";

export interface SafePasswordProps {
  prompt: string;
  language?: Lang;
  busy?: boolean;
  error?: string | null;
  onSubmit: (password: string) => Promise<void> | void;
  onCancel?: () => void;
}

/**
 * Separate password box outside the message list.
 * The password is sent only to PATCH /mira/jobs/{id} and wiped after sending, on error, and on unmount.
 */
export function SafePassword({
  prompt,
  language = "en",
  busy = false,
  error = null,
  onSubmit,
  onCancel,
}: SafePasswordProps) {
  const copy = MIRA_COPY[language];
  const [value, setValue] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);

  const wipe = () => {
    setValue("");
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  };

  useEffect(() => {
    return () => {
      wipe();
    };
  }, []);

  useEffect(() => {
    if (error) {
      wipe();
    }
  }, [error]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (busy || !value) return;
    const password = value;
    wipe();
    await onSubmit(password);
  };

  return (
    <form className="mira-miss" onSubmit={handleSubmit} aria-label={copy.passwordLabel}>
      <b>{prompt}</b>
      {error && <p role="alert">{error}</p>}
      <div className="mira-cmp" style={{ margin: "10px 0 0" }}>
        <input
          ref={inputRef}
          type="password"
          autoComplete="off"
          aria-label={copy.passwordLabel}
          placeholder={copy.passwordPlaceholder}
          value={value}
          disabled={busy}
          onChange={e => setValue(e.target.value)}
        />
      </div>
      <div className="mira-foot">
        <button type="submit" className="mira-pl mira-s" disabled={busy || !value}>
          {copy.passwordSubmit}
        </button>
        {onCancel && (
          <button
            type="button"
            className="mira-pl"
            disabled={busy}
            onClick={() => {
              wipe();
              onCancel();
            }}
          >
            {copy.cancel}
          </button>
        )}
      </div>
    </form>
  );
}
