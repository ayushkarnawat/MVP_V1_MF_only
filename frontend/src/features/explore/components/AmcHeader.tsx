import { Link } from "react-router";
import { paths } from "@/shell/nav/paths";
import { formatPercent } from "@/lib/format";
import { exploreCopy as copy } from "../exploreCopy";
import { formatDate } from "../exploreFormat";
import type { AmcHeaderProps } from "./AmcHeader.props";
import { FilterChips } from "./FilterChips";

function formatDisplayDate(iso: string | null | undefined): string {
  const formatted = formatDate(iso);
  return formatted === "—" ? "—" : formatted.replace(/^0/, "");
}

function formatIndianInteger(value: bigint): string {
  const s = value.toString();
  if (s.length <= 3) return s;
  const last3 = s.slice(-3);
  const rest = s.slice(0, -3);
  return `${rest.replace(/\B(?=(\d{2})+(?!\d))/g, ",")},${last3}`;
}

function formatAumCr(aumLakhs: string | null): string | null {
  if (aumLakhs === null) return null;
  const match = aumLakhs.trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return null;
  const isNeg = match[1] === "-";
  const paddedInt = match[2].padStart(3, "0");
  const wholeCrStr = paddedInt.slice(0, -2);
  const firstFracDigit = paddedInt.slice(-2, -1);
  let wholeCr = BigInt(wholeCrStr);
  if (firstFracDigit >= "5") {
    wholeCr += 1n;
  }
  const grouped = formatIndianInteger(wholeCr);
  return isNeg && wholeCr > 0n ? `-${grouped}` : grouped;
}

export function AmcHeader({
  name,
  fundCount,
  plan,
  onPlan,
  asOf,
  totalAum,
  averageRet3y,
}: AmcHeaderProps) {
  const planLabel = plan === "regular" ? copy.category.planRegular : copy.category.planDirect;
  const displayAsOf = formatDisplayDate(asOf);
  const aumCr = formatAumCr(totalAum);
  const avgRet = averageRet3y !== null ? formatPercent(averageRet3y) : null;
  const aumText =
    aumCr !== null
      ? copy.amc.statsLine.replace("{count}", String(fundCount)).replace("{total}", aumCr)
      : null;
  const avgText =
    avgRet !== null && avgRet !== "—"
      ? copy.amc.statsAvg.replace("{pct}", avgRet)
      : null;

  return (
    <div data-testid="ex-amc-header" style={{ display: "grid", gap: "var(--space-4)" }}>
      <nav
        data-testid="ex-amc-crumb"
        aria-label={copy.category.crumbLabel}
        style={{
          display: "flex",
          alignItems: "center",
          gap: "var(--space-1)",
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        <Link
          to={paths.explore.root()}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
          style={{ color: "inherit", textDecoration: "none", borderRadius: "var(--radius-sm)" }}
        >
          {copy.category.crumbRoot}
        </Link>
        {name && (
          <>
            <span aria-hidden="true">{copy.category.crumbSeparator}</span>
            <strong style={{ color: "var(--ui-text)", fontWeight: "var(--type-h2-weight)" }}>{name}</strong>
          </>
        )}
      </nav>

      <header
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-4)",
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "grid", gap: "var(--space-1)" }}>
          <h1
            data-testid="ex-amc-name"
            style={{
              margin: 0,
              fontFamily: "var(--font-display)",
              fontSize: "var(--type-h1-size)",
              fontWeight: "var(--type-h1-weight)",
              lineHeight: "var(--type-h1-line-height)",
              color: "var(--ui-text)",
            }}
          >
            {name}
          </h1>
          <p
            data-testid="ex-amc-subline"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.category.subline
              .replace("{count}", String(fundCount))
              .replace("{plan}", planLabel)
              .replace("{date}", displayAsOf)}
          </p>
          {(aumText !== null || avgText !== null) && (
            <p
              data-testid="ex-amc-stats"
              style={{
                margin: 0,
                display: "flex",
                flexWrap: "wrap",
                gap: "var(--space-2)",
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {aumText !== null && <span>{aumText}</span>}
              {avgText !== null && <span>{avgText}</span>}
            </p>
          )}
        </div>

        <div data-testid="ex-amc-plan">
          <FilterChips
            options={[
              { value: "direct", label: copy.category.planDirect },
              { value: "regular", label: copy.category.planRegular },
            ]}
            value={[plan]}
            exclusive
            ariaLabel={`${copy.category.planDirect} ${copy.category.planRegular}`}
            onChange={([nextPlan]) => {
              if (nextPlan === "direct" || nextPlan === "regular") {
                onPlan(nextPlan);
              }
            }}
          />
        </div>
      </header>
    </div>
  );
}
