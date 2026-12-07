import { useCallback, useEffect, useRef, useState, type MutableRefObject } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate, formatPercent } from "@/lib/format";
import { getFitConsent, postFitConsent } from "../api";
import { exploreCopy as copy } from "../exploreCopy";
import type { FitResult } from "../types";
import { useExploreSection } from "../useExploreSection";

export interface PortfolioFitCardProps {
  schemeId: string;
  scope: string;
  onAddStatement: () => void;
}

type ConsentState =
  | { status: "loading" }
  | { status: "ready"; accepted: boolean; content: string }
  | { status: "error"; error: unknown };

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
        gap: "var(--space-3)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "var(--space-2)" }}>
        <span style={{ fontFamily: "var(--font-display)", fontSize: "var(--type-h2-size)", fontWeight: "var(--type-h2-weight)" }}>
          {copy.fitTitle}
        </span>
        <span style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
          Look-through as of 31 Oct 2026
        </span>
      </div>
      <div style={{ display: "flex", gap: "var(--space-3)", alignItems: "center" }}>
        <div
          className="tnum"
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-display-size)",
            fontWeight: "var(--type-display-weight)",
          }}
        >
          62%
        </div>
        <div style={{ flex: 1, display: "grid", gap: "var(--space-1)" }}>
          <strong style={{ fontSize: "var(--type-caption-size)" }}>Overlap by stock</strong>
          <span style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
            11 stocks shared with 4 of your funds.
          </span>
        </div>
      </div>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--type-caption-size)" }}>
        <thead>
          <tr style={{ color: "var(--ui-text-muted)", textAlign: "left" }}>
            <th style={{ paddingBlock: "var(--space-1)" }}>Shared stock</th>
            <th style={{ paddingBlock: "var(--space-1)", textAlign: "right" }}>In this fund</th>
            <th style={{ paddingBlock: "var(--space-1)", textAlign: "right" }}>In yours</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td style={{ paddingBlock: "var(--space-1)" }}>Northwind Bank</td>
            <td style={{ paddingBlock: "var(--space-1)", textAlign: "right" }}>8.2%</td>
            <td style={{ paddingBlock: "var(--space-1)", textAlign: "right" }}>6.1%</td>
          </tr>
          <tr>
            <td style={{ paddingBlock: "var(--space-1)" }}>Cedar Tech</td>
            <td style={{ paddingBlock: "var(--space-1)", textAlign: "right" }}>6.4%</td>
            <td style={{ paddingBlock: "var(--space-1)", textAlign: "right" }}>4.0%</td>
          </tr>
        </tbody>
      </table>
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
        <h3
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
          }}
        >
          {copy.fitLockedTitle}
        </h3>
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
            borderRadius: "999px",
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
  description,
  submitting,
  onGive,
  onDecline,
}: {
  description: string;
  submitting: boolean;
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
        <h3
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
          }}
        >
          {copy.consentTitle}
        </h3>
        <p
          className="max-w-lg"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {description}
        </p>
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
              borderRadius: "999px",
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
              borderRadius: "999px",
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
  const path = `/explore/funds/${encodeURIComponent(schemeId)}/portfolio-fit?${new URLSearchParams({ scope })}`;
  const fit = useExploreSection<FitResult>(path);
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
          Look-through as of {formatDate(data.as_of)}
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
            overlap by stock
          </p>
        </div>

        <div className="flex-1 min-w-0" style={{ display: "grid", gap: "var(--space-2)" }}>
          <div
            aria-hidden="true"
            style={{
              width: "100%",
              height: "var(--space-2)",
              borderRadius: "999px",
              background: "var(--ui-card)",
              overflow: "hidden",
            }}
          >
            <div
              className="motion-reduce:transition-none"
              style={{
                width: `${pctValue}%`,
                height: "100%",
                borderRadius: "999px",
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
            Shares{" "}
            <strong style={{ color: "var(--ui-text)" }}>
              {data.shared_stocks.length} {data.shared_stocks.length === 1 ? "stock" : "stocks"}
            </strong>{" "}
            with{" "}
            <strong style={{ color: "var(--ui-text)" }}>
              {uniqueFunds.size} of your funds
            </strong>
            . Descriptive only: it shows what you already own, not what to do.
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
            <thead>
              <tr
                className="border-b border-[var(--ui-divider)]"
                style={{ color: "var(--ui-text-muted)", textAlign: "left" }}
              >
                <th style={{ padding: "var(--space-2) var(--space-2) var(--space-2) 0", fontWeight: "var(--type-body-medium-weight)" }}>
                  Shared stock
                </th>
                <th style={{ padding: "var(--space-2)", textAlign: "right", fontWeight: "var(--type-body-medium-weight)" }}>
                  In this fund
                </th>
                <th style={{ padding: "var(--space-2)", textAlign: "right", fontWeight: "var(--type-body-medium-weight)" }}>
                  In your portfolio
                </th>
                <th style={{ padding: "var(--space-2) 0 var(--space-2) var(--space-2)", fontWeight: "var(--type-body-medium-weight)" }}>
                  Held via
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
                    {copy.fitMessages.heldVia.replace("{count}", String(stock.held_via.length))}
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
  const [submittingConsent, setSubmittingConsent] = useState(false);
  const shouldFocusHeadingRef = useRef(false);

  const loadConsent = useCallback(() => {
    let active = true;
    setConsentState({ status: "loading" });
    getFitConsent()
      .then((res) => {
        if (!active) return;
        setConsentState({ status: "ready", accepted: res.accepted, content: res.content });
      })
      .catch((error: unknown) => {
        if (!active) return;
        setConsentState({ status: "error", error });
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => loadConsent(), [loadConsent]);

  const handleGiveConsent = async () => {
    setSubmittingConsent(true);
    try {
      await postFitConsent("give");
      shouldFocusHeadingRef.current = true;
      setDeclined(false);
      setConsentState((prev) => ({
        status: "ready",
        accepted: true,
        content: prev.status === "ready" ? prev.content : copy.consentDescription,
      }));
    } catch (error: unknown) {
      setConsentState({ status: "error", error });
    } finally {
      setSubmittingConsent(false);
    }
  };

  const handleConsentRequired = useCallback(() => {
    setConsentState((prev) => ({
      status: "ready",
      accepted: false,
      content: prev.status === "ready" ? prev.content : copy.consentDescription,
    }));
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
        description={consentState.content || copy.consentDescription}
        submitting={submittingConsent}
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
