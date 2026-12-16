import type { ContractBWealth, WealthClass } from "@/types/qaFixes";
import { paths } from "@/shell/nav/paths";
import { formatLegendPercent, soonRows } from "./allocationCopy";
import { allocationGreCopy } from "./allocationGreCopy";
import { netPropertyRow, trackedShare } from "./allocationMapping";
import type { AllocationPayload } from "./allocationMapping";
import { formatPercent, formatRupeesWhole } from "./homeFormat";

interface ClassBarRow {
  key: "mutual_funds" | "gold" | "real_estate_net";
  label: string;
  valueText: string;
  shareText: string;
  shareWidth: number;
  color: string;
  href: string;
}

const CLASS_COLORS: Record<ClassBarRow["key"], string> = {
  mutual_funds: "var(--c1)",
  gold: "var(--c2)",
  real_estate_net: "var(--c3)",
};

function classHref(key: ClassBarRow["key"]): string {
  switch (key) {
    case "mutual_funds":
      return paths.mutualFunds.root();
    case "gold":
      return paths.gold();
    case "real_estate_net":
      return paths.realEstate();
  }
}

function rowsFromContract(contractWealth: ContractBWealth): ClassBarRow[] {
  return contractWealth.classes
    .filter((item: WealthClass) => item.tracked)
    .map((item: WealthClass) => ({
      key: item.key,
      label: allocationGreCopy.classBar.classLabels[item.key],
      valueText: formatRupeesWhole(item.value_rupees),
      shareText: formatPercent(String(item.share_pct), { digits: 1 }),
      shareWidth: Math.max(0, Math.min(100, item.share_pct)),
      color: CLASS_COLORS[item.key],
      href: classHref(item.key),
    }));
}

function rowsFromLegacy(data: AllocationPayload): ClassBarRow[] {
  const property = netPropertyRow(data);
  const rows: ClassBarRow[] = [];

  const goldRow = data.classes.find((row) => row.key === "gold");
  if (goldRow) {
    const pct = trackedShare(goldRow.value, data.tracked_wealth);
    rows.push({
      key: "gold",
      label: allocationGreCopy.classBar.classLabels.gold,
      valueText: formatRupeesWhole(goldRow.value),
      shareText: formatLegendPercent(pct),
      shareWidth: Math.max(0, Math.min(100, Number(pct ?? 0))),
      color: CLASS_COLORS.gold,
      href: classHref("gold"),
    });
  }

  if (property) {
    rows.push({
      key: "real_estate_net",
      label: allocationGreCopy.classBar.classLabels.real_estate_net,
      valueText: formatRupeesWhole(property.value),
      shareText: formatLegendPercent(property.percentage),
      shareWidth: Math.max(0, Math.min(100, Number(property.percentage ?? 0))),
      color: CLASS_COLORS.real_estate_net,
      href: classHref("real_estate_net"),
    });
  }

  return rows;
}

export function ShareOfWealth({
  data,
  contractWealth,
}: {
  data: AllocationPayload | null;
  contractWealth?: ContractBWealth | null;
}) {
  if (!contractWealth && (!data || typeof data.tracked_wealth !== "string")) {
    return null;
  }

  const rows = contractWealth ? rowsFromContract(contractWealth) : rowsFromLegacy(data!);

  const untrackedLabels = contractWealth
    ? contractWealth.untracked.map((key) => allocationGreCopy.classBar.untrackedLabels[key])
    : data
      ? soonRows(data.classes).map((row) => row.label)
      : [];

  const untrackedLine =
    untrackedLabels.length > 0
      ? `${untrackedLabels.join(", ")}${allocationGreCopy.classBar.untrackedSuffix}`
      : null;

  const roughNote =
    data && (data.rough_entry_count ?? 0) > 0
      ? (data.footnotes ?? []).find((note) => note.startsWith("includes"))
      : undefined;

  return (
    <section
      data-testid="qf-home-class-section"
      className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
    >
      <div className="text-[length:var(--type-caption-size)] font-semibold text-[var(--ui-text-muted)]">
        {allocationGreCopy.classBar.heading}
      </div>

      <div
        data-testid="qf-home-class-bar"
        aria-hidden="true"
        className="my-2.5 flex h-2.5 overflow-hidden rounded-[9px] bg-[var(--ui-card)]"
      >
        {rows.map((row) => (
          <span
            key={row.key}
            style={{ width: `${row.shareWidth}%`, backgroundColor: row.color }}
            className="block h-full"
          />
        ))}
      </div>

      <div role="list">
        {rows.map((row) => (
          <div
            key={row.key}
            role="listitem"
            className="border-b border-[var(--ui-divider)] last:border-b-0"
          >
            <a
              href={row.href}
              data-testid={`qf-home-class-row-${row.key}`}
              className="flex items-center justify-between py-2 text-[13px] text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
            >
              <span className="flex items-center gap-2">
                <span
                  aria-hidden="true"
                  style={{ backgroundColor: row.color }}
                  className="h-2 w-2 shrink-0 rounded-full"
                />
                <span>{row.label}</span>
              </span>
              <span title={row.valueText} className="font-medium tabular-nums">
                {row.valueText} · <span>{row.shareText}</span>
              </span>
            </a>
          </div>
        ))}
      </div>

      {untrackedLine ? (
        <p
          data-testid="qf-home-untracked-line"
          className="mt-2.5 text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
        >
          {untrackedLine}
        </p>
      ) : null}

      {roughNote ? (
        <p className="mt-2 text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {roughNote}
        </p>
      ) : null}
    </section>
  );
}
