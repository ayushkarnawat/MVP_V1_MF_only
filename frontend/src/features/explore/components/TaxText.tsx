import { formatDate } from "@/lib/format";
import { exploreSchemeFactsCopy as copy } from "../exploreCopy";
import type { TaxTextProps } from "./TaxText.props";

export function TaxText({ tax }: TaxTextProps) {
  return (
    <section
      data-testid="ex-facts-tax"
      style={{
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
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
          {copy.taxTitle}
        </h2>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.taxSub}
        </span>
      </div>

      {tax.status === "ready" ? (
        <>
          {(tax.slab_based || tax.long_term_after_months !== null) && (
            <table
              style={{
                width: "100%",
                borderCollapse: "collapse",
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
              }}
            >
              <thead>
                <tr>
                  <th
                    scope="col"
                    style={{
                      textAlign: "left",
                      fontWeight: "var(--type-display-weight)",
                      color: "var(--ui-text-muted)",
                      paddingBottom: "var(--space-2)",
                      borderBottom: "1px solid var(--ui-divider)",
                    }}
                  >
                    {copy.taxColumns.held}
                  </th>
                  <th
                    scope="col"
                    style={{
                      textAlign: "right",
                      fontWeight: "var(--type-display-weight)",
                      color: "var(--ui-text-muted)",
                      paddingBottom: "var(--space-2)",
                      borderBottom: "1px solid var(--ui-divider)",
                    }}
                  >
                    {copy.taxColumns.treatment}
                  </th>
                </tr>
              </thead>
              <tbody>
                {tax.slab_based ? (
                  <tr data-testid="ex-facts-tax-row">
                    <td
                      colSpan={2}
                      style={{
                        color: "var(--ui-text)",
                        paddingTop: "var(--space-2)",
                        paddingBottom: "var(--space-2)",
                      }}
                    >
                      {copy.slabBased}
                    </td>
                  </tr>
                ) : (
                  <>
                    <tr data-testid="ex-facts-tax-row">
                      <td
                        style={{
                          color: "var(--ui-text)",
                          paddingTop: "var(--space-2)",
                          paddingBottom: "var(--space-2)",
                          borderBottom: "1px solid var(--ui-divider)",
                        }}
                      >
                        {copy.heldUpTo.replace("{n}", String(tax.long_term_after_months))}
                      </td>
                      <td
                        style={{
                          textAlign: "right",
                          color: "var(--ui-text)",
                          paddingTop: "var(--space-2)",
                          paddingBottom: "var(--space-2)",
                          borderBottom: "1px solid var(--ui-divider)",
                        }}
                      >
                        {copy.shortTerm}
                      </td>
                    </tr>
                    <tr data-testid="ex-facts-tax-row">
                      <td
                        style={{
                          color: "var(--ui-text)",
                          paddingTop: "var(--space-2)",
                          paddingBottom: "var(--space-2)",
                        }}
                      >
                        {copy.heldOver.replace("{n}", String(tax.long_term_after_months))}
                      </td>
                      <td
                        style={{
                          textAlign: "right",
                          color: "var(--ui-text)",
                          paddingTop: "var(--space-2)",
                          paddingBottom: "var(--space-2)",
                        }}
                      >
                        {copy.longTerm}
                      </td>
                    </tr>
                  </>
                )}
              </tbody>
            </table>
          )}
          <p
            data-testid="ex-facts-tax-disclaimer"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.taxDisclaimer.replace("{date}", formatDate(tax.effective_from))}
          </p>
        </>
      ) : (
        <p
          data-testid="ex-facts-tax-unavailable"
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.taxUnavailable}
        </p>
      )}
    </section>
  );
}
