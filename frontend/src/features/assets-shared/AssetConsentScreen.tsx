import { useState } from "react";
import { Button } from "../../components/ui/button";
import { LEGAL_PATHS } from "../legal/ConsentNotice";
import type { AssetConsentScreenProps } from "./AssetConsentScreen.props";
import { assetsShellCopy } from "./assetsShellCopy";

interface NoticeRow {
  raw: string;
  label: string;
  value: string;
}

interface NoticePanel {
  heading: string | null;
  rows: NoticeRow[];
}

function parseNoticePanels(content: string): NoticePanel[] {
  const panels: NoticePanel[] = [];
  for (const line of content.split("\n")) {
    if (!line.trim()) continue;
    const sep = line.indexOf(": ");
    if (sep === -1) {
      panels.push({ heading: line, rows: [] });
    } else {
      let current = panels[panels.length - 1];
      if (!current) {
        current = { heading: null, rows: [] };
        panels.push(current);
      }
      current.rows.push({
        raw: line,
        label: line.slice(0, sep),
        value: line.slice(sep + 2),
      });
    }
  }
  return panels;
}

export function AssetConsentScreen({ notice, onAgree, onCancel }: AssetConsentScreenProps) {
  const [agreed, setAgreed] = useState(false);
  const panels = parseNoticePanels(notice.content);

  return (
    <div className="mx-auto max-w-[780px] p-[var(--space-6)] font-body text-[var(--ui-text)]">
      <h1 className="m-0 mb-1.5 font-display text-[22px] font-bold text-[var(--ui-text)]">
        {assetsShellCopy.consent.title}
      </h1>
      <p className="mb-3.5 text-xs text-[var(--ui-text-muted)]">
        {assetsShellCopy.consent.intro}
      </p>

      {panels.map((panel, index) => (
        <section
          key={panel.heading ?? `panel-${index}`}
          className={`rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)] ${
            index > 0 ? "mt-[var(--space-3)]" : ""
          }`}
        >
          {panel.heading && (
            <h2 className="mb-[var(--space-3)] font-display text-[15px] font-bold text-[var(--ui-text)]">
              {panel.heading}
            </h2>
          )}
          <div>
            {panel.rows.map((row) => (
              <div key={row.raw} className="py-1.5">
                <span className="sr-only">{row.raw}</span>
                <div
                  aria-hidden="true"
                  className="flex justify-between gap-[var(--space-3)] text-[12.5px]"
                >
                  <span className="text-[var(--ui-text-muted)]">{row.label}</span>
                  <span className="text-right font-semibold text-[var(--ui-text)]">
                    {row.value}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </section>
      ))}

      <div className="mt-3.5">
        <label className="inline-flex cursor-pointer items-center gap-[var(--space-2)] text-xs font-bold text-[var(--ui-text)]">
          <input
            type="checkbox"
            checked={agreed}
            onChange={(e) => setAgreed(e.target.checked)}
            className="h-3.5 w-3.5 rounded border-[var(--ui-border)] accent-[var(--pos)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          />
          <span>
            {assetsShellCopy.consent.agree}{" "}
            <a
              href={LEGAL_PATHS.privacy_policy}
              target="_blank"
              rel="noopener noreferrer"
              className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {assetsShellCopy.consent.privacyPolicy}
            </a>
          </span>
        </label>
      </div>

      <div className="mt-[var(--space-4)] flex items-center justify-between">
        <Button type="button" variant="secondary" size="sm" onClick={onCancel}>
          {assetsShellCopy.consent.notNow}
        </Button>
        <Button type="button" variant="primary" size="sm" disabled={!agreed} onClick={onAgree}>
          {assetsShellCopy.consent.agreeAndContinue}
        </Button>
      </div>
    </div>
  );
}
