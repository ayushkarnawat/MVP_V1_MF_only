import { useId, useState, type FormEvent } from "react";
import type { BannerRecord } from "../../lib/adminModulesTypes";
import { Banner } from "../../ui/Banner";
import { endBanner, setBanner } from "./emailApi";
import { emailCopy as copy } from "./emailCopy";
import "./emailPage.css";

export interface BannerEditorProps {
  initialData: BannerRecord | null;
  onSaved: (record: BannerRecord | null) => void;
  onCancel?: () => void;
}

export function BannerEditor({ initialData, onSaved, onCancel }: BannerEditorProps) {
  const [text, setText] = useState(initialData?.text ?? "");
  const [tone, setTone] = useState<"info" | "warn">(initialData?.tone ?? "info");
  const [startsAt, setStartsAt] = useState(initialData?.starts_at ?? "");
  const [endsAt, setEndsAt] = useState(initialData?.ends_at ?? "");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const textId = useId();
  const toneId = useId();
  const startsId = useId();
  const endsId = useId();
  const reasonId = useId();

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmedReason = reason.trim();
    if (!trimmedReason) {
      setError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const saved = await setBanner({
        text: text.trim(),
        tone,
        starts_at: startsAt,
        ends_at: endsAt,
        reason: trimmedReason,
      });
      onSaved(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.NEW_reason);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleEnd() {
    if (!initialData) return;
    const trimmedReason = reason.trim();
    if (!trimmedReason) {
      setError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await endBanner(initialData.id, trimmedReason);
      onSaved(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.NEW_reason);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="ad-em-form" onSubmit={handleSubmit}>
      <div>
        <label htmlFor={textId} className="ad-lbl">
          <span>{copy.NEW_bannerText}</span>
        </label>
        <textarea
          id={textId}
          required
          maxLength={300}
          className="ad-inp ad-em-ta"
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      </div>

      <div>
        <label htmlFor={toneId} className="ad-lbl">
          <span>{copy.NEW_tone}</span>
        </label>
        <select
          id={toneId}
          className="ad-inp ad-em-select"
          value={tone}
          onChange={(event) => setTone(event.target.value as "info" | "warn")}
        >
          <option value="info">info</option>
          <option value="warn">warn</option>
        </select>
      </div>

      <div className="ad-em-grid2">
        <div>
          <label htmlFor={startsId} className="ad-lbl">
            <span>{copy.NEW_starts}</span>
          </label>
          <input
            id={startsId}
            type="datetime-local"
            required
            className="ad-inp ad-em-input"
            value={startsAt}
            onChange={(event) => setStartsAt(event.target.value)}
          />
        </div>
        <div>
          <label htmlFor={endsId} className="ad-lbl">
            <span>{copy.NEW_ends}</span>
          </label>
          <input
            id={endsId}
            type="datetime-local"
            required
            className="ad-inp ad-em-input"
            value={endsAt}
            onChange={(event) => setEndsAt(event.target.value)}
          />
        </div>
      </div>

      <div>
        <div className="ad-lbl">
          <label htmlFor={reasonId}>{copy.NEW_reason}</label>
          <span className="ad-chip ad-chip-neg ad-req-chip">Required</span>
        </div>
        <textarea
          id={reasonId}
          required
          className="ad-inp ad-reason-ta"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </div>

      {error ? (
        <Banner tone="neg" role="alert">
          {error}
        </Banner>
      ) : null}

      <div className="ad-em-form-actions">
        {onCancel ? (
          <button
            type="button"
            className="ad-btn ad-btn-o ad-btn-s"
            data-clickable=""
            data-effect="cancel-site-banner"
            onClick={onCancel}
          >
            {copy.NEW_cancel}
          </button>
        ) : null}
        {initialData ? (
          <button
            type="button"
            className="ad-btn ad-btn-o ad-btn-s"
            disabled={submitting}
            data-clickable=""
            data-effect="end-site-banner"
            onClick={handleEnd}
          >
            {copy.NEW_end}
          </button>
        ) : null}
        <button
          type="submit"
          className="ad-btn ad-btn-s"
          disabled={submitting}
          data-clickable=""
          data-effect="save-site-banner"
        >
          {copy.NEW_save}
        </button>
      </div>
    </form>
  );
}
