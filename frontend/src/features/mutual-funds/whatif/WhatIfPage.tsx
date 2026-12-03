import { useMemo } from "react";
import { AlertTriangle, Info } from "lucide-react";
import { AssumptionsStep } from "./AssumptionsStep";
import { CompareStep } from "./CompareStep";
import { CostsStep } from "./CostsStep";
import { MemberChip } from "./MemberChip";
import { PickMember } from "./PickMember";
import { ReplaceStep } from "./ReplaceStep";
import { SellStep } from "./SellStep";
import { StepBar } from "./StepBar";
import { DISCLAIMER_BANNER, RECENT_PRICE_MISSING, STANDARD_LINE, TAX_UNAVAILABLE, WHAT_IF_COPY } from "./whatIfCopy";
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

            {response.unavailable_funds?.map(fund => (
              <div
                key={`${fund.scheme_id}-${fund.member_id ?? "all"}`}
                data-testid="mf-wi-unavailable-banner"
                role="alert"
                className="wi-ban wi-b-w"
              >
                <AlertTriangle size={16} aria-hidden="true" />
                <span>
                  <b>{fund.scheme_name}</b>: {fund.text || TAX_UNAVAILABLE}
                </span>
              </div>
            ))}

            {(response.withheld?.reason === "recent_price_missing" ||
              (response.withheld?.reason === "tax_rule_missing" &&
                (!response.unavailable_funds || response.unavailable_funds.length === 0))) && (
              <div data-testid="mf-wi-withheld-banner" role="alert" className="wi-ban wi-b-w">
                <AlertTriangle size={16} aria-hidden="true" />
                <span>
                  {response.withheld.text ||
                    (response.withheld.reason === "recent_price_missing"
                      ? RECENT_PRICE_MISSING
                      : TAX_UNAVAILABLE)}
                </span>
              </div>
            )}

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
              <AssumptionsStep
                {...props}
                member={member}
                draft={draft}
                request={request}
                response={response}
                onDraftChange={setDraft}
                onBack={model.back}
                onCompare={model.next}
              />
            )}

            {step === "compare" && (
              <CompareStep
                {...props}
                member={member}
                draft={draft}
                request={request}
                response={response}
                onSaveJournal={handleSaveJournal}
                onChangeAssumptions={() => model.setStep("assumptions")}
                onSaveReport={props.onSaveReport}
              />
            )}
          </>
        ))}

      <div data-testid="mf-wi-standard-line" className="wi-disc">
        {STANDARD_LINE}
      </div>
    </div>
  );
}
