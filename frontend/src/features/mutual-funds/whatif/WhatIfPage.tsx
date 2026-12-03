import { useMemo } from "react";
import { Bookmark, Info } from "lucide-react";
import { CostsStep } from "./CostsStep";
import { MemberChip } from "./MemberChip";
import { PickMember } from "./PickMember";
import { ReplaceStep } from "./ReplaceStep";
import { SellStep } from "./SellStep";
import { StepBar } from "./StepBar";
import { DISCLAIMER_BANNER, STANDARD_LINE, WHAT_IF_COPY } from "./whatIfCopy";
import { emptyWhatIfResponse, useWhatIf } from "./useWhatIf";
import * as whatIfApi from "./whatIfApi";
import type { WhatIfPageProps } from "./whatIfTypes";
import "./whatif.css";

export function WhatIfPage(props: WhatIfPageProps) {
  const api = useMemo(() => ({ ...whatIfApi, saveWhatIfNote: props.saveNote ?? whatIfApi.saveWhatIfNote }), [props.saveNote]);
  const model = useWhatIf({ initial: props, api });
  const { step, member, members, draft, setDraft } = model;
  const response = model.response ?? emptyWhatIfResponse();
  const request = model.request ?? props.request;
  const status = props.status ?? model.status;
  const onRetry = props.onRetry ?? model.retry;
  const needsMember = !member;

  const handleSaveJournal = async () => {
    const saved = await model.saveJournal();
    if (saved && props.navigate) props.navigate(saved.link);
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
          <PickMember members={members} onPickMember={model.pickMember} />
        ) : (
          <>
            <MemberChip member={member} />

            {step === "sell" && (
              <SellStep {...props} member={member} draft={draft} request={request} response={response} onDraftChange={setDraft} onNext={model.next} />
            )}

            {step === "replace" && (
              <ReplaceStep {...props} member={member} draft={draft} request={request} response={response} onDraftChange={setDraft} onNext={model.next} onBack={model.back} />
            )}

            {step === "costs" && (
              <CostsStep {...props} member={member} draft={draft} request={request} response={response} onDraftChange={setDraft} onNext={model.next} onBack={model.back} />
            )}

            {step === "assumptions" && (
              <div className="wi-footer">
                <button
                  type="button"
                  data-clickable=""
                  data-effect="navigate"
                  className="wi-btn o"
                  onClick={model.back}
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
