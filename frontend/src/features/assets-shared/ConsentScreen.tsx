import { useState } from "react";
import { AlertTriangle, Ban, Check, Info, Lock, TrendingUp } from "lucide-react";
import { Button } from "../../components/ui/button";

export interface ConsentScreenProps {
  eyebrow?: string;
  title: string;
  helper?: string;
  content: string;
  agreeLabel: string;
  privacyPolicyLabel: string;
  privacyPolicyHref: string;
  cancelLabel: string;
  confirmLabel: string;
  loading?: boolean;
  error?: string | null;
  withdrawn?: boolean;
  withdrawnMessage?: string;
  onAgree: () => void;
  onCancel: () => void;
}

interface ParsedBullet {
  raw: string;
  text: string;
  isWithdrawWarning: boolean;
}

const BULLET_ICONS = [Lock, TrendingUp, Info, Ban, Check] as const;

function stripMarkdown(line: string): string {
  return line.replace(/\*\*/g, "").replace(/^[-•]\s+/, "").trim();
}

function parseBullets(content: string): ParsedBullet[] {
  const bullets: ParsedBullet[] = [];
  for (const line of content.split("\n")) {
    const cleaned = stripMarkdown(line);
    if (!cleaned) continue;
    bullets.push({
      raw: line,
      text: cleaned,
      isWithdrawWarning: /\bwithdraw/i.test(cleaned),
    });
  }
  return bullets;
}

export function ConsentScreen({
  eyebrow,
  title,
  helper,
  content,
  agreeLabel,
  privacyPolicyLabel,
  privacyPolicyHref,
  cancelLabel,
  confirmLabel,
  loading = false,
  error = null,
  withdrawn = false,
  withdrawnMessage = "Consent withdrawn. Your details have been removed.",
  onAgree,
  onCancel,
}: ConsentScreenProps) {
  const [agreed, setAgreed] = useState(false);
  const bullets = parseBullets(content);
  const regularBullets = bullets.filter((b) => !b.isWithdrawWarning);
  const warningBullets = bullets.filter((b) => b.isWithdrawWarning);

  return (
    <div
      data-testid="qf-consent-card"
      className="mx-auto max-w-[440px] overflow-hidden rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-5 py-[18px] font-body text-[var(--ui-text)]"
    >
      {eyebrow && (
        <div className="text-[11px] font-bold uppercase tracking-[0.06em] text-[var(--ui-text-muted)]">
          {eyebrow}
        </div>
      )}
      <h1 className="mt-1 mb-0.5 font-display text-[18px] font-bold text-[var(--ui-text)]">
        {title}
      </h1>
      {helper && (
        <p className="mb-1.5 text-xs text-[var(--ui-text-muted)]">{helper}</p>
      )}

      {withdrawn && (
        <div
          role="status"
          data-testid="qf-consent-withdrawn"
          className="mt-3 rounded-[10px] border border-[var(--ui-border)] bg-[var(--ui-card)] px-3 py-2.5 text-[13px] text-[var(--ui-text)]"
        >
          {withdrawnMessage}
        </div>
      )}

      {error && (
        <div
          role="alert"
          data-testid="qf-consent-error"
          className="mt-3 rounded-[10px] bg-[var(--neg-bg)] px-3 py-2.5 text-[13px] text-[var(--neg-text)]"
        >
          {error}
        </div>
      )}

      <div className="mt-1">
        {regularBullets.map((bullet, index) => {
          const Icon = BULLET_ICONS[index % BULLET_ICONS.length];
          return (
            <div
              key={`${index}-${bullet.raw}`}
              data-testid="qf-consent-bullet"
              className="flex items-center gap-3 border-b border-[var(--ui-divider)] py-2.5 last:border-b-0"
            >
              <span
                aria-hidden="true"
                className="grid h-[30px] w-[30px] flex-none place-items-center rounded-[9px] bg-[var(--ui-card)] text-[var(--ui-text-muted)]"
              >
                <Icon className="h-4 w-4" strokeWidth={2} />
              </span>
              <span className="text-[13px] text-[var(--ui-text)]">{bullet.text}</span>
            </div>
          );
        })}
      </div>

      {warningBullets.map((bullet, index) => (
        <div
          key={`warn-${index}-${bullet.raw}`}
          data-testid="qf-consent-withdraw-warning"
          className="mt-3 flex items-center gap-3 rounded-[10px] border border-[var(--ui-border)] bg-[var(--ui-card)] px-3 py-2.5"
        >
          <span
            aria-hidden="true"
            className="grid h-[30px] w-[30px] flex-none place-items-center rounded-[9px] bg-[var(--ui-elevated)] text-[var(--ui-text-muted)]"
          >
            <AlertTriangle className="h-4 w-4" strokeWidth={2} />
          </span>
          <span className="text-[13px] font-bold text-[var(--ui-text)]">
            {bullet.text}
          </span>
        </div>
      ))}

      <div className="mt-3.5">
        <label className="inline-flex cursor-pointer items-center gap-2.5 text-[13px] text-[var(--ui-text)]">
          <input
            type="checkbox"
            data-testid="qf-consent-agree"
            checked={agreed}
            disabled={loading}
            onChange={(e) => setAgreed(e.target.checked)}
            className="h-[18px] w-[18px] rounded-[5px] border-2 border-[var(--ui-border)] accent-[var(--pos)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          />
          <span>
            {agreeLabel}{" "}
            <a
              href={privacyPolicyHref}
              target="_blank"
              rel="noopener noreferrer"
              className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {privacyPolicyLabel}
            </a>
          </span>
        </label>
      </div>

      <div className="mt-3.5 flex items-center justify-end gap-2.5">
        <Button
          type="button"
          variant="secondary"
          size="sm"
          data-testid="qf-consent-cancel"
          disabled={loading}
          onClick={onCancel}
        >
          {cancelLabel}
        </Button>
        <Button
          type="button"
          variant="primary"
          size="sm"
          data-testid="qf-consent-submit"
          disabled={!agreed || loading}
          onClick={onAgree}
        >
          {loading ? "Saving…" : confirmLabel}
        </Button>
      </div>
    </div>
  );
}
