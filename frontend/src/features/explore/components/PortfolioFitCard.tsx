import { useCallback, useEffect, useRef, useState, type MutableRefObject } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { useFundSection } from "@/features/individual-fund/useFundSection";
import { formatDate, formatPercent } from "@/lib/format";
import { getFitConsent, getPortfolioFit, postFitConsent } from "../api";
import { exploreCopy as copy } from "../exploreCopy";
import type { FitResult } from "../types";

export interface PortfolioFitCardProps {
  schemeId: string;
  scope: string;
  onAddStatement: () => void;
}

type ConsentState =
  | { status: "loading" }
  | { status: "ready"; accepted: boolean }
  | { status: "error"; error: unknown };

function fillCount(template: string, value: number | string, token = "{count}"): string {
  return template.replace(token, String(value));
}

// Fixed decorative placeholder (S4b): bars only, no invented figures or names.
function PlaceholderBar({ width, height = "var(--space-3)" }: { width: string; height?: string }) {
  return <div style={{ width, height, borderRadius: "var(--radius-sm)", background: "var(--ui-divider)" }} />;
}

function BlurredFitPreview() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none select-none blur-sm opacity-50"
      style={{
        position: "absolute",
        inset: 0,
        padding: "var(--space-4)",
        display: "grid",
        alignContent: "start",
        gap: "var(--space-3)",
      }}
    >
      <PlaceholderBar width="40%" height="var(--space-4)" />
      <div style={{ display: "flex", gap: "var(--space-3)", alignItems: "center" }}>
        <PlaceholderBar width="var(--space-12)" height="var(--space-8)" />
        <div style={{ flex: 1, display: "grid", gap: "var(--space-2)" }}>
          <PlaceholderBar width="50%" />
          <PlaceholderBar width="80%" />
        </div>
      </div>
      <PlaceholderBar width="100%" />
      <PlaceholderBar width="100%" />
      <PlaceholderBar width="100%" />
    </div>
  );
}

function LockedFitCard({ onAddStatement }: { onAddStatement: () => void }) {
  return (
    <section
      role="region"
      aria-label={copy.fitLockedTitle}
      data-testid="ex-fit-locked"
      className="border border-[var(--ui-border)]"
      style={{
        position: "relative",
        overflow: "hidden",
        borderRadius: "var(--radius-lg)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <BlurredFitPreview />
      <div
        style={{
          position: "relative",
          zIndex: 1,
          display: "grid",
          justifyItems: "center",
          textAlign: "center",
          gap: "var(--space-2)",
          padding: "var(--space-6)",
          background: "color-mix(in srgb, var(--ui-elevated) 78%, transparent)",
        }}
      >
        <span
          data-testid="ex-state-unlock"
          className="tracking-wider"
          style={{
            fontSize: "var(--type-caption-size)",
            fontWeight: "var(--type-body-medium-weight)",
            color: "var(--pos-text)",
          }}
        >
          {copy.states.unlock}
        </span>
        <h2
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
          }}
        >
          {copy.fitLockedTitle}
        </h2>
        <p
          className="max-w-md"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.fitLockedDescription}
        </p>
        <button
          type="button"
          onClick={onAddStatement}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none hover:opacity-90"
          style={{
            marginTop: "var(--space-2)",
            padding: "var(--space-2) var(--space-4)",
            borderRadius: "var(--radius-lg)",
            border: "none",
            background: "var(--pos)",
            color: "var(--ui-elevated)",
            fontFamily: "var(--font-body)",
            fontSize: "var(--type-body-medium-size)",
            fontWeight: "var(--type-body-medium-weight)",
            cursor: "pointer",
            transition: "opacity var(--motion-fast)",
          }}
        >
          {copy.addStatement}
        </button>
      </div>
    </section>
  );
}

function ConsentStepCard({
  submitting,
  failed,
  onGive,
  onDecline,
}: {
  submitting: boolean;
  failed: boolean;
  onGive: () => void;
  onDecline: () => void;
}) {
  return (
    <section
      role="region"
      aria-label={copy.consentTitle}
      data-testid="ex-fit-consent"
      className="border border-[var(--ui-border)]"
      style={{
        position: "relative",
        overflow: "hidden",
        borderRadius: "var(--radius-lg)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <BlurredFitPreview />
      <div
        style={{
          position: "relative",
          zIndex: 1,
          display: "grid",
          justifyItems: "center",
          textAlign: "center",
          gap: "var(--space-2)",
          padding: "var(--space-6)",
          background: "color-mix(in srgb, var(--ui-elevated) 84%, transparent)",
        }}
      >
        <span
          data-testid="ex-state-unlock"
          className="tracking-wider"
          style={{
            fontSize: "var(--type-caption-size)",
            fontWeight: "var(--type-body-medium-weight)",
            color: "var(--pos-text)",
          }}
        >
          {copy.states.unlock}
        </span>
        <h2
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
          }}
        >
          {copy.consentTitle}
        </h2>
        <p
          className="max-w-lg"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.consentDescription}
        </p>
        {failed && (
          <p
            role="alert"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.fitCard.consentFailed}
          </p>
        )}
        <div
          style={{
            marginTop: "var(--space-2)",
            display: "flex",
            flexWrap: "wrap",
            gap: "var(--space-2)",
            justifyContent: "center",
          }}
        >
          <button
            type="button"
            data-testid="ex-fit-consent-give"
            disabled={submitting}
            onClick={onGive}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none hover:opacity-90"
            style={{
              padding: "var(--space-2) var(--space-4)",
              borderRadius: "var(--radius-lg)",
              border: "none",
              background: "var(--pos)",
              color: "var(--ui-elevated)",
              fontFamily: "var(--font-body)",
              fontSize: "var(--type-body-medium-size)",
              fontWeight: "var(--type-body-medium-weight)",
              cursor: submitting ? "wait" : "pointer",
              transition: "opacity var(--motion-fast)",
            }}
          >
            {copy.consentAccept}
          </button>
          <button
            type="button"
            data-testid="ex-fit-consent-later"
            disabled={submitting}
            onClick={onDecline}
            className="border border-[var(--ui-border)] focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none hover:bg-[var(--ui-row-hover)]"
            style={{
              padding: "var(--space-2) var(--space-4)",
              borderRadius: "var(--radius-lg)",
              background: "var(--ui-elevated)",
              color: "var(--ui-text)",
              fontFamily: "var(--font-body)",
              fontSize: "var(--type-body-medium-size)",
              fontWeight: "var(--type-body-medium-weight)",
              cursor: submitting ? "wait" : "pointer",
              transition: "background-color var(--motion-fast)",
            }}
          >
            {copy.consentDecline}
          </button>
        </div>
      </div>
    </section>
  );
}

function UnavailableMessageCard({ message }: { message: string }) {
  return (
    <section
      data-testid="ex-fit-card"
      className="border border-[var(--ui-border)]"
      style={{
        display: "grid",
        gap: "var(--space-2)",
        padding: "var(--space-4)",
        borderRadius: "var(--radius-lg)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <h2
        style={{
          margin: 0,
          fontFamily: "var(--font-display)",
          fontSize: "var(--type-h2-size)",
          fontWeight: "var(--type-h2-weight)",
          lineHeight: "var(--type-h2-line-height)",
        }}
      >
        {copy.fitTitle}
      </h2>
      <p
        style={{
          margin: 0,
          fontSize: "var(--type-body-size)",
          lineHeight: "var(--type-body-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {message}
      </p>
    </section>
  );
}

function PortfolioFitContent({
  schemeId,
  scope,
  onAddStatement,
  shouldFocusHeadingRef,
  onConsentRequired,
}: {
  schemeId: string;
  scope: string;
  onAddStatement: () => void;
  shouldFocusHeadingRef: MutableRefObject<boolean>;
  onConsentRequired: () => void;
}) {
  // Fit is consent-sensitive: getPortfolioFit sends no-store, so a result cannot outlive consent withdrawal.
  const fit = useFundSection<FitResult>(() => getPortfolioFit(schemeId, scope), [schemeId, scope]);
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (fit.status === "ready" && shouldFocusHeadingRef.current) {
      shouldFocusHeadingRef.current = false;
      headingRef.current?.focus();
    }
  }, [fit.status, shouldFocusHeadingRef]);

  useEffect(() => {
    if (fit.status === "unavailable" && fit.reason === "consent_required") {
      onConsentRequired();
    }
  }, [fit.status, fit.reason, onConsentRequired]);

  if (fit.status === "loading" || fit.status === "error") {
    return (
      <SectionState status={fit.status} label={copy.fitTitle} onRetry={fit.retry}>
        {null}
      </SectionState>
    );
  }

  if (fit.status === "unavailable") {
    if (fit.reason === "no_portfolio") {
      return <LockedFitCard onAddStatement={onAddStatement} />;
    }
    if (fit.reason === "no_lookthrough") {
      return <UnavailableMessageCard message={copy.fitMessages.stillAnalysing} />;
    }
    if (fit.reason === "no_disclosure") {
      return <UnavailableMessageCard message={copy.fitMessages.noDisclosure} />;
    }
    return null;
  }

  const data = fit.data;
  if (!data) return null;

  const pctValue = Math.max(0, Math.min(100, Number(data.overlap_pct) || 0));
  const uniqueFunds = new Set<string>();
  for (const stock of data.shared_stocks) {
    for (const via of stock.held_via) {
      uniqueFunds.add(via.scheme_id);
    }
  }
  const showTruncated = data.partial || data.caveats.includes("portfolio_list_truncated");

  return (
    <section
      data-testid="ex-fit-card"
      className="border border-[var(--ui-border)]"
      style={{
        display: "grid",
        gap: "var(--space-3)",
        padding: "var(--space-4)",
        borderRadius: "var(--radius-lg)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          flexWrap: "wrap",
          gap: "var(--space-2)",
        }}
      >
        <h2
          ref={headingRef}
          tabIndex={-1}
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
          }}
        >
          {copy.fitTitle}
        </h2>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {fillCount(copy.fitCard.lookThroughAsOf, formatDate(data.as_of), "{date}")}
        </span>
      </div>

      <div
        style={{
          display: "flex",
          gap: "var(--space-4)",
          alignItems: "center",
          flexWrap: "wrap",
        }}
      >
        <div>
          <div
            data-testid="ex-fit-ring"
            className="tnum"
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "var(--type-display-size)",
              fontWeight: "var(--type-display-weight)",
              lineHeight: "var(--type-display-line-height)",
              color: "var(--ui-text)",
            }}
          >
            {formatPercent(data.overlap_pct)}
          </div>
          <p
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.fitCard.overlapByStock}
          </p>
        </div>

        <div className="flex-1 min-w-0" style={{ display: "grid", gap: "var(--space-2)" }}>
          <div
            aria-hidden="true"
            style={{
              width: "100%",
              height: "var(--space-2)",
              borderRadius: "var(--radius-lg)",
              background: "var(--ui-card)",
              overflow: "hidden",
            }}
          >
            <div
              className="motion-reduce:transition-none"
              style={{
                width: `${pctValue}%`,
                height: "100%",
                borderRadius: "var(--radius-lg)",
                background: "var(--pos)",
                transition: "width var(--motion-reveal)",
              }}
            />
          </div>
          <p
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.fitCard.shares}{" "}
            <strong style={{ color: "var(--ui-text)" }}>
              {fillCount(data.shared_stocks.length === 1 ? copy.fitCard.stocksOne : copy.fitCard.stocksMany, data.shared_stocks.length)}
            </strong>{" "}
            {copy.fitCard.sharesWith}{" "}
            <strong style={{ color: "var(--ui-text)" }}>
              {fillCount(copy.fitMessages.heldVia, uniqueFunds.size)}
            </strong>
            .{" "}{copy.fitCard.descriptive}
          </p>
        </div>
      </div>

      {data.shared_stocks.length > 0 && (
        <div style={{ overflowX: "auto" }}>
          <table
            data-testid="ex-fit-table"
            style={{
              width: "100%",
              borderCollapse: "collapse",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
            }}
          >
            <caption className="sr-only">{copy.fitTitle}</caption>
            <thead>
              <tr
                className="border-b border-[var(--ui-divider)]"
                style={{ color: "var(--ui-text-muted)", textAlign: "left" }}
              >
                <th scope="col" style={{ padding: "var(--space-2) var(--space-2) var(--space-2) 0", fontWeight: "var(--type-body-medium-weight)" }}>
                  {copy.fitCard.sharedStock}
                </th>
                <th scope="col" style={{ padding: "var(--space-2)", textAlign: "right", fontWeight: "var(--type-body-medium-weight)" }}>
                  {copy.fitCard.inThisFund}
                </th>
                <th scope="col" style={{ padding: "var(--space-2)", textAlign: "right", fontWeight: "var(--type-body-medium-weight)" }}>
                  {copy.fitCard.inYourPortfolio}
                </th>
                <th scope="col" style={{ padding: "var(--space-2) 0 var(--space-2) var(--space-2)", fontWeight: "var(--type-body-medium-weight)" }}>
                  {copy.fitCard.heldViaHeader}
                </th>
              </tr>
            </thead>
            <tbody>
              {data.shared_stocks.map((stock) => (
                <tr
                  key={stock.isin}
                  data-testid="ex-fit-row"
                  className="border-b border-[var(--ui-divider)] hover:bg-[var(--ui-row-hover)]"
                >
                  <td style={{ padding: "var(--space-2) var(--space-2) var(--space-2) 0", color: "var(--ui-text)" }}>
                    {stock.name}
                  </td>
                  <td className="tnum" style={{ padding: "var(--space-2)", textAlign: "right", color: "var(--ui-text)" }}>
                    {formatPercent(stock.weight_in_fund)}
                  </td>
                  <td className="tnum" style={{ padding: "var(--space-2)", textAlign: "right", color: "var(--ui-text)" }}>
                    {formatPercent(stock.weight_in_portfolio)}
                  </td>
                  <td style={{ padding: "var(--space-2) 0 var(--space-2) var(--space-2)", color: "var(--ui-text-muted)" }}>
                    {fillCount(copy.fitMessages.heldVia, stock.held_via.length)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div style={{ display: "grid", gap: "var(--space-1)" }}>
        {data.caveats.includes("disclosure_may_be_weeks_old") && (
          <p
            data-testid="ex-fit-caveat"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.disclosureCaveat}
          </p>
        )}
        {data.caveats.includes("overlap_not_good_or_bad") && (
          <p
            data-testid="ex-fit-caveat"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.overlapCaveat}
          </p>
        )}
        {showTruncated && (
          <p
            data-testid="ex-fit-caveat"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.fitMessages.truncated
              .replace("{counted}", String(data.portfolio_stocks_counted))
              .replace("{total}", String(data.portfolio_stocks_total))}
          </p>
        )}
      </div>
    </section>
  );
}

export function PortfolioFitCard({ schemeId, scope, onAddStatement }: PortfolioFitCardProps) {
  const [consentState, setConsentState] = useState<ConsentState>({ status: "loading" });
  const [declined, setDeclined] = useState(false);
  const [prevSchemeId, setPrevSchemeId] = useState(schemeId);
  const [submittingConsent, setSubmittingConsent] = useState(false);
  const [consentFailed, setConsentFailed] = useState(false);
  const shouldFocusHeadingRef = useRef(false);
  // Bumped on every load and on unmount: a response is applied only if it still holds the latest id.
  const consentRequestRef = useRef(0);
  const mountedRef = useRef(true);

  // A "Not now" belongs to one fund; a different fund asks again.
  if (schemeId !== prevSchemeId) {
    setPrevSchemeId(schemeId);
    setDeclined(false);
  }

  const loadConsent = useCallback(() => {
    const requestId = ++consentRequestRef.current;
    setConsentState({ status: "loading" });
    getFitConsent()
      .then((res) => {
        if (requestId !== consentRequestRef.current) return;
        setConsentState({ status: "ready", accepted: res.accepted });
      })
      .catch((error: unknown) => {
        if (requestId !== consentRequestRef.current) return;
        setConsentState({ status: "error", error });
      });
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    loadConsent();
    return () => {
      mountedRef.current = false;
      consentRequestRef.current += 1;
    };
  }, [loadConsent]);

  const handleGiveConsent = async () => {
    setSubmittingConsent(true);
    setConsentFailed(false);
    try {
      await postFitConsent("give");
      if (!mountedRef.current) return;
      shouldFocusHeadingRef.current = true;
      setDeclined(false);
      setConsentState({ status: "ready", accepted: true });
    } catch {
      // A failed save stays on the consent card; it is not a failed Fit load.
      if (mountedRef.current) setConsentFailed(true);
    } finally {
      if (mountedRef.current) setSubmittingConsent(false);
    }
  };

  const handleConsentRequired = useCallback(() => {
    setConsentState({ status: "ready", accepted: false });
  }, []);

  if (declined) {
    return <LockedFitCard onAddStatement={onAddStatement} />;
  }

  if (consentState.status === "loading" || consentState.status === "error") {
    return (
      <SectionState status={consentState.status} label={copy.fitTitle} onRetry={loadConsent}>
        {null}
      </SectionState>
    );
  }

  if (!consentState.accepted) {
    return (
      <ConsentStepCard
        submitting={submittingConsent}
        failed={consentFailed}
        onGive={handleGiveConsent}
        onDecline={() => setDeclined(true)}
      />
    );
  }

  return (
    <PortfolioFitContent
      schemeId={schemeId}
      scope={scope}
      onAddStatement={onAddStatement}
      shouldFocusHeadingRef={shouldFocusHeadingRef}
      onConsentRequired={handleConsentRequired}
    />
  );
}
