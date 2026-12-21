import { SectionState } from "@/features/individual-fund/components/SectionState";
import { initialsOf } from "@/features/individual-fund/fundFormat";
import { useFundSection } from "@/features/individual-fund/useFundSection";
import { formatDate } from "@/lib/format";
import { getFundManager } from "../api";
import { exploreCopy, exploreManagerCopy as copy } from "../exploreCopy";
import type { Manager, ManagerSection } from "../types";
import type { ManagerCardProps } from "./ManagerCard.props";
import { monthLabel } from "./MonthPicker";
import { TrackRecord } from "./TrackRecord";

type FactKey = keyof typeof copy.facts;

interface FactRow {
  key: FactKey;
  value: string;
  note: string | null;
}

function buildFacts(manager: Manager): FactRow[] {
  const sinceValue =
    manager.managing_since !== null && manager.tenure_years !== null
      ? copy.sinceValue
          .replace("{month}", monthLabel(manager.managing_since))
          .replace("{years}", manager.tenure_years)
      : "—";

  const educationValue =
    manager.qualifications !== null ? manager.qualifications : copy.dataUnavailable;
  const educationNote =
    manager.qualifications !== null && manager.qualifications_as_of !== null
      ? copy.qualificationsAsOf.replace("{date}", formatDate(manager.qualifications_as_of))
      : null;

  return [
    { key: "since", value: sinceValue, note: null },
    { key: "others", value: String(manager.other_funds_count), note: null },
    { key: "experience", value: copy.dataUnavailable, note: null },
    { key: "education", value: educationValue, note: educationNote },
  ];
}

export function ManagerCard({ schemeId, amcName }: ManagerCardProps) {
  const section = useFundSection<ManagerSection>(
    (signal) => getFundManager(schemeId, signal),
    [schemeId]
  );

  return (
    <div
      data-testid="ex-mgr-card"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
      }}
    >
      {section.status === "loading" && (
        <div data-testid="ex-mgr-loading">
          <SectionState status="loading" label={exploreCopy.tabs.fundManager}>
            {null}
          </SectionState>
        </div>
      )}

      {section.status === "error" && (
        <div data-testid="ex-mgr-error">
          <SectionState
            status="error"
            label={exploreCopy.tabs.fundManager}
            reason={section.reason}
            onRetry={section.retry}
          >
            {null}
          </SectionState>
        </div>
      )}

      {(section.status === "unavailable" ||
        (section.status === "ready" &&
          (section.data === null || section.data.managers.length === 0))) && (
        <p
          data-testid="ex-mgr-unavailable"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {exploreCopy.states.managerMissing}
        </p>
      )}

      {section.status === "ready" &&
        section.data !== null &&
        section.data.managers.length > 0 &&
        section.data.managers.map((manager, index) => {
          const roleText =
            manager.role === null
              ? null
              : amcName !== null
                ? copy.roleLine
                    .replace("{role}", manager.role)
                    .replace("{amc}", amcName)
                : manager.role;

          const facts = buildFacts(manager);
          const sourceText = copy.source.replace(
            "{month}",
            monthLabel(section.data!.reference_period)
          );

          return (
            <article
              key={`${manager.name}-${index}`}
              data-testid="ex-mgr-person"
              className="grid grid-cols-1 lg:grid-cols-[1fr_1.2fr]"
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
                    data-testid="ex-mgr-name"
                    style={{
                      margin: 0,
                      fontFamily: "var(--type-h2-font)",
                      fontSize: "var(--type-body-size)",
                      fontWeight: "var(--type-h2-weight)",
                      color: "var(--ui-text)",
                    }}
                  >
                    {manager.name}
                  </h2>
                  <span
                    data-testid="ex-mgr-source"
                    style={{
                      fontSize: "var(--type-caption-size)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    {sourceText}
                  </span>
                </div>

                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "var(--space-3)",
                  }}
                >
                  <span
                    data-testid="ex-mgr-initials"
                    aria-hidden="true"
                    style={{
                      width: "var(--space-8)",
                      height: "var(--space-8)",
                      borderRadius: "50%",
                      background: "var(--ui-card)",
                      color: "var(--ui-text)",
                      display: "inline-flex",
                      alignItems: "center",
                      justifyContent: "center",
                      flexShrink: 0,
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-h2-weight)",
                    }}
                  >
                    {initialsOf(manager.name)}
                  </span>
                  <div style={{ minWidth: 0 }}>
                    <b
                      aria-hidden="true"
                      style={{
                        display: "block",
                        fontSize: "var(--type-body-medium-size)",
                        fontWeight: "var(--type-body-medium-weight)",
                        lineHeight: "var(--type-body-medium-line-height)",
                        color: "var(--ui-text)",
                      }}
                    >
                      {manager.name}
                    </b>
                    {roleText !== null && (
                      <p
                        data-testid="ex-mgr-role"
                        style={{
                          margin: 0,
                          fontSize: "var(--type-caption-size)",
                          lineHeight: "var(--type-caption-line-height)",
                          color: "var(--ui-text-muted)",
                        }}
                      >
                        {roleText}
                      </p>
                    )}
                  </div>
                </div>

                <dl
                  style={{
                    margin: 0,
                    display: "grid",
                    gap: "var(--space-1)",
                  }}
                >
                  {facts.map((fact) => (
                    <div
                      key={fact.key}
                      data-testid="ex-mgr-fact"
                      data-key={fact.key}
                      style={{
                        display: "grid",
                        gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr)",
                        gap: "var(--space-3)",
                        alignItems: "baseline",
                      }}
                    >
                      <dt
                        style={{
                          fontSize: "var(--type-caption-size)",
                          lineHeight: "var(--type-caption-line-height)",
                          color: "var(--ui-text-muted)",
                        }}
                      >
                        {copy.facts[fact.key]}
                      </dt>
                      <dd
                        style={{
                          margin: 0,
                          display: "grid",
                          gap: "var(--space-1)",
                          justifyItems: "end",
                          textAlign: "right",
                        }}
                      >
                        <span
                          data-testid="ex-mgr-fact-value"
                          style={{
                            fontSize: "var(--type-body-medium-size)",
                            fontWeight: "var(--type-body-medium-weight)",
                            lineHeight: "var(--type-body-medium-line-height)",
                            color: "var(--ui-text)",
                          }}
                        >
                          {fact.value}
                        </span>
                        {fact.note !== null && (
                          <span
                            data-testid="ex-mgr-fact-note"
                            style={{
                              fontSize: "var(--type-caption-size)",
                              lineHeight: "var(--type-caption-line-height)",
                              color: "var(--ui-text-muted)",
                            }}
                          >
                            {fact.note}
                          </span>
                        )}
                      </dd>
                    </div>
                  ))}
                </dl>
              </section>

              <TrackRecord records={manager.track_record} />
            </article>
          );
        })}
    </div>
  );
}
