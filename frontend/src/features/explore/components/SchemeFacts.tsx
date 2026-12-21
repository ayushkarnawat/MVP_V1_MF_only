import { SectionState } from "@/features/individual-fund/components/SectionState";
import { useFundSection } from "@/features/individual-fund/useFundSection";
import { formatDate, formatRupees } from "@/lib/format";
import { getSchemeDetails } from "../api";
import { exploreCopy, exploreSchemeFactsCopy as copy } from "../exploreCopy";
import type { FactsReady, SchemeDetails } from "../types";
import { ExitLoadSlabs } from "./ExitLoadSlabs";
import type { SchemeFactsProps } from "./SchemeFacts.props";
import { TaxText } from "./TaxText";

type FactRowKey = keyof typeof copy.rows;

function formatMinimum(facts: FactsReady): string {
  const hasLumpsum = facts.min_lumpsum.state === "known" && facts.min_lumpsum.value !== null;
  const hasSip = facts.min_sip.state === "known" && facts.min_sip.value !== null;
  if (!hasLumpsum && !hasSip) return "—";
  const lumpsum = hasLumpsum ? formatRupees(facts.min_lumpsum.value) : "—";
  const sip = hasSip ? formatRupees(facts.min_sip.value) : "—";
  return copy.minimumValue.replace("{lumpsum}", lumpsum).replace("{sip}", sip);
}

function formatLockIn(facts: FactsReady): string {
  if (facts.lock_in_months.state !== "known" || facts.lock_in_months.value === null) {
    return "—";
  }
  if (facts.lock_in_months.value === 0) {
    return copy.lockInNone;
  }
  return copy.lockInMonths.replace("{n}", String(facts.lock_in_months.value));
}

function buildFactRows(facts: FactsReady): Array<{ key: FactRowKey; value: string }> {
  return [
    {
      key: "launch",
      value:
        facts.launch_date.state === "known" && facts.launch_date.value !== null
          ? formatDate(facts.launch_date.value)
          : "—",
    },
    {
      key: "benchmark",
      value:
        facts.benchmark_name.state === "known" && facts.benchmark_name.value !== null
          ? facts.benchmark_name.value
          : "—",
    },
    {
      key: "minimum",
      value: formatMinimum(facts),
    },
    {
      key: "lock_in",
      value: formatLockIn(facts),
    },
    {
      key: "redemption",
      value:
        facts.redemption_days.state === "known" && facts.redemption_days.value !== null
          ? copy.redemptionDays.replace("{n}", String(facts.redemption_days.value))
          : "—",
    },
    {
      key: "objective",
      value:
        facts.objective.state === "known" && facts.objective.value !== null
          ? facts.objective.value
          : "—",
    },
  ];
}

export function SchemeFacts({ schemeId }: SchemeFactsProps) {
  const section = useFundSection<SchemeDetails>(
    (signal) => getSchemeDetails(schemeId, signal),
    [schemeId]
  );

  return (
    <div
      data-testid="ex-facts-card"
      style={{
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
      }}
    >
      {section.status === "loading" && (
        <div data-testid="ex-facts-loading">
          <SectionState status="loading" label={exploreCopy.tabs.schemeDetails}>
            {null}
          </SectionState>
        </div>
      )}

      {(section.status === "error" || section.status === "unavailable") && (
        <div data-testid="ex-facts-error">
          <SectionState
            status="error"
            label={exploreCopy.tabs.schemeDetails}
            onRetry={section.retry}
          >
            {null}
          </SectionState>
        </div>
      )}

      {section.status === "ready" && section.data && (
        <div
          className="grid grid-cols-1 lg:grid-cols-[1.2fr_1fr]"
          style={{ gap: "var(--space-3)", alignItems: "start" }}
        >
          <section
            style={{
              background: "var(--ui-elevated)",
              border: "1px solid var(--ui-border)",
              borderRadius: "var(--radius-lg)",
              padding: "var(--space-4)",
              display: "grid",
              gap: "var(--space-3)",
            }}
          >
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                alignItems: "baseline",
                gap: "var(--space-2)",
              }}
            >
              <h2
                style={{
                  margin: 0,
                  fontFamily: "var(--type-h2-font)",
                  fontSize: "var(--type-h2-size)",
                  fontWeight: "var(--type-h2-weight)",
                  lineHeight: "var(--type-h2-line-height)",
                  color: "var(--ui-text)",
                }}
              >
                {copy.title}
              </h2>
              {section.data.facts.status === "ready" &&
                (section.data.facts.latest_source !== null ||
                  section.data.facts.facts_as_of !== null) && (
                  <div
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "baseline",
                      gap: "var(--space-2)",
                    }}
                  >
                    {section.data.facts.latest_source !== null && (
                      <span
                        data-testid="ex-facts-source"
                        style={{
                          fontSize: "var(--type-caption-size)",
                          lineHeight: "var(--type-caption-line-height)",
                          color: "var(--ui-text-muted)",
                        }}
                      >
                        {copy.sourceKinds[section.data.facts.latest_source.kind]}
                      </span>
                    )}
                    {section.data.facts.facts_as_of !== null && (
                      <span
                        data-testid="ex-facts-asof"
                        style={{
                          fontSize: "var(--type-caption-size)",
                          lineHeight: "var(--type-caption-line-height)",
                          color: "var(--ui-text-muted)",
                        }}
                      >
                        {copy.asOf.replace(
                          "{date}",
                          formatDate(section.data.facts.facts_as_of)
                        )}
                      </span>
                    )}
                  </div>
                )}
            </div>

            {section.data.facts.status === "ready" ? (
              <dl
                style={{
                  margin: 0,
                  display: "grid",
                  gap: "var(--space-2)",
                }}
              >
                {buildFactRows(section.data.facts).map((row) => (
                  <div
                    key={row.key}
                    data-testid="ex-facts-row"
                    data-key={row.key}
                    style={{
                      display: "grid",
                      gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1.5fr)",
                      gap: "var(--space-3)",
                      alignItems: "baseline",
                      paddingTop: "var(--space-1)",
                      paddingBottom: "var(--space-1)",
                    }}
                  >
                    <dt
                      style={{
                        margin: 0,
                        fontSize: "var(--type-caption-size)",
                        lineHeight: "var(--type-caption-line-height)",
                        color: "var(--ui-text-muted)",
                      }}
                    >
                      {copy.rows[row.key]}
                    </dt>
                    <dd
                      style={{
                        margin: 0,
                        textAlign: "right",
                        fontSize: "var(--type-body-medium-size)",
                        fontWeight: "var(--type-body-medium-weight)",
                        lineHeight: "var(--type-body-medium-line-height)",
                        color: "var(--ui-text)",
                      }}
                    >
                      <span data-testid="ex-facts-value">{row.value}</span>
                    </dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p
                data-testid="ex-facts-unavailable"
                style={{
                  margin: 0,
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {copy.factsReasons[section.data.facts.reason]}
              </p>
            )}
          </section>

          <div style={{ display: "grid", gap: "var(--space-3)" }}>
            {section.data.facts.status === "ready" && (
              <ExitLoadSlabs exitLoad={section.data.facts.exit_load} />
            )}
            <TaxText tax={section.data.tax} />
          </div>
        </div>
      )}
    </div>
  );
}
