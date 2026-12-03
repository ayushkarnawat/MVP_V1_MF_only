import { useLocation } from "react-router";
import { formatDayMonth, rowsInScope } from "@/lib/freshness/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import { useFreshness } from "@/lib/freshness/useFreshness";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../components/ui/select";
import { useScope } from "../scope/ScopeContext";
import { useRegistry } from "../registry/RegistryContext";
import { resolveRoute } from "../nav/resolve";

export function FamilySelector() {
  const scope = useScope();
  const { pathname } = useLocation();
  const routes = useRegistry();
  const { data: freshness } = useFreshness();
  if (resolveRoute(pathname, routes)?.scope !== "family-or-member" || scope.members.length === 0) return null;
  const single = scope.members.length === 1;
  const value = single ? scope.members[0].id : scope.viewMode === "aggregate" ? "aggregate" : scope.memberId ?? "aggregate";
  const selectedLabel = value === "aggregate" ? "Family Combined" : scope.members.find(m => m.id === value)?.name ?? "Family Combined";
  const rows = freshness?.rows ?? [];
  const scopedRows = rowsInScope(rows, { viewMode: scope.viewMode, memberId: scope.memberId });
  const outdatedInScope = scopedRows.find(row => row.status === "outdated");

  return <Select value={value} onValueChange={id => id === "aggregate" ? scope.setAggregate() : scope.setMember(id)}>
    <SelectTrigger aria-label="Portfolio scope" className="w-48 border-[var(--shell-border-input)] bg-[var(--shell-card)] font-body text-[var(--shell-text)] focus:ring-[var(--shell-accent)]">
      <span className="!flex min-w-0 items-center gap-2 truncate">
        {outdatedInScope && (
          <span
            data-testid={`mf-fr-dot-${outdatedInScope.member_id}`}
            aria-hidden="true"
            className="size-1.5 shrink-0 rounded-full bg-[var(--warn-text)]"
          />
        )}
        <SelectValue>{selectedLabel}</SelectValue>
      </span>
    </SelectTrigger>
    <SelectContent className="border-[var(--shell-divider)] bg-[var(--shell-card)] text-[var(--shell-text)]">
      {!single && <SelectItem value="aggregate" className="text-[var(--shell-text)] focus:bg-[var(--shell-page)] focus:text-[var(--shell-text)]">Family Combined</SelectItem>}
      {scope.members.map(member => {
        const row = rows.find(r => r.member_id === member.id);
        const showDot = Boolean(row && (row.status === "due_soon" || row.status === "outdated"));
        const sub = !row || !row.last_date
          ? null
          : row.status === "due_soon"
            ? `${FR.soon} · up to ${formatDayMonth(row.last_date)}`
            : row.status === "outdated"
              ? `${FR.daysOld(row.days ?? 0)} · up to ${formatDayMonth(row.last_date)}`
              : null;
        return (
          <SelectItem key={member.id} value={member.id} className="text-[var(--shell-text)] focus:bg-[var(--shell-page)] focus:text-[var(--shell-text)]">
            {showDot || sub ? (
              <span className="flex items-center gap-2">
                <span className="flex flex-col">
                  <span>{member.name}</span>
                  {sub && <span className="text-xs text-[var(--ui-text-muted)]">{sub}</span>}
                </span>
                {showDot && (
                  <span
                    data-testid={`mf-fr-dot-${member.id}`}
                    aria-hidden="true"
                    className="ml-auto size-1.5 shrink-0 rounded-full bg-[var(--warn-text)]"
                  />
                )}
              </span>
            ) : member.name}
          </SelectItem>
        );
      })}
    </SelectContent>
  </Select>;
}
