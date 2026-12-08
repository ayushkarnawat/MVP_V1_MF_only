import { useContext } from "react";
import { ScopeContext } from "@/shell/scope/ScopeContext";

/** The scope every Explore route accepts: the selected member's id in member view, else "family".
 * Reads the context directly (not useScope) so a surface rendered without the shell stays on family. */
export function useExploreScope(): string {
  const scope = useContext(ScopeContext);
  return scope?.viewMode === "member" && scope.memberId ? scope.memberId : "family";
}

/** Adds scope to an Explore path; the family default leaves the URL unchanged so cached URLs stay the same. */
export function withScope(path: string, scope: string): string {
  if (scope === "family") return path;
  return `${path}${path.includes("?") ? "&" : "?"}scope=${encodeURIComponent(scope)}`;
}
