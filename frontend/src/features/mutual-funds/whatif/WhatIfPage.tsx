import { useState } from "react";
import { Bookmark, Info } from "lucide-react";
import { MemberChip } from "./MemberChip";
import { PickMember } from "./PickMember";
import { SellStep } from "./SellStep";
import { StepBar } from "./StepBar";
import { DISCLAIMER_BANNER, STANDARD_LINE, WHAT_IF_COPY } from "./whatIfCopy";
import type { WhatIfDraft, WhatIfPageProps } from "./whatIfTypes";
import "./whatif.css";

export function WhatIfPage(props: WhatIfPageProps) {
  const {
    step,
    member,
    members,
    scope,
    draft: initialDraft,
    request,
    status = "ready",
    onRetry,
    saveNote,
    navigate,
  } = props;

  const [draft, setDraft] = useState<WhatIfDraft>(initialDraft);
  const needsMember = scope === "family" || !member;

  const handlePickMember = (memberId: string) => {
    setDraft(prev => ({ ...prev, memberId }));
  };

  const handleSaveJournal = async () => {
    if (!saveNote) return;
    const saved = await saveNote({ request, as: "note" });
    if (navigate) navigate(saved.link);
  };

  return (
    <div data-testid="mf-wi-page" className="wi-page">
      <div className="wi-ph">
        <div>
          <h1>{WHAT_IF_COPY.title}</h1>
          <div className="wi-sub">{WHAT_IF_COPY.subtitle}</div>
        </div>
      </div>

      <StepBar current={step} />

      <div data-testid="mf-wi-banner" className="wi-ban wi-b-i">
        <Info size={16} aria-hidden="true" />
        <span>{DISCLAIMER_BANNER}</span>
      </div>

      {status === "loading" && (
        <div role="status" className="wi-cd">
          {WHAT_IF_COPY.loading}
        </div>
      )}

      {status === "error" && (
        <div role="alert" className="wi-ban wi-b-w">
          <span>{WHAT_IF_COPY.error}</span>
          {onRetry && (
            <button
              type="button"
              data-clickable=""
              data-effect="retry"
              className="wi-btn s"
              onClick={onRetry}
            >
              {WHAT_IF_COPY.retry}
            </button>
          )}
        </div>
      )}

      {status === "ready" &&
        (needsMember ? (
          <PickMember members={members} onPickMember={handlePickMember} />
        ) : (
          <>
            <MemberChip member={member} />

            {step === "sell" && (
              <SellStep {...props} draft={draft} onDraftChange={setDraft} />
            )}

            {(step === "replace" || step === "costs" || step === "assumptions") && (
              <div className="wi-footer">
                <button
                  type="button"
                  data-clickable=""
                  data-effect="navigate"
                  className="wi-btn o"
                  onClick={() => {}}
                >
                  {WHAT_IF_COPY.back}
                </button>
              </div>
            )}

            {step === "compare" && (
              <div className="wi-cd">
                <div className="wi-f">
                  <button
                    type="button"
                    data-testid="mf-wi-save-journal"
                    data-clickable=""
                    data-effect="open"
                    className="wi-btn o s"
                    onClick={handleSaveJournal}
                  >
                    <Bookmark size={14} aria-hidden="true" />
                    {WHAT_IF_COPY.saveJournal}
                  </button>
                </div>
              </div>
            )}
          </>
        ))}

      <div data-testid="mf-wi-standard-line" className="wi-disc">
        {STANDARD_LINE}
      </div>
    </div>
  );
}
