import { useRef } from "react";
import { AddDataMenuItems } from "./AddDataMenuItems";
import { paths } from "./nav/paths";
import { useRegistry } from "./registry/RegistryContext";
import { useImport, useScope } from "./scope/ScopeContext";

export function AddDataMenu() {
  const details = useRef<HTMLDetailsElement>(null);
  const { viewMode, memberId } = useScope();
  const { openImport } = useImport();
  const routes = useRegistry();
  const member = viewMode === "member" ? memberId ?? undefined : undefined;
  const gold = routes.find(route => route.id === "portfolio-gold")?.status === "live";
  const property = routes.find(route => route.id === "portfolio-real-estate")?.status === "live";
  return <details ref={details} className="relative">
    <summary data-testid="qf-nav-add-data" className="list-none [&::-webkit-details-marker]:hidden cursor-pointer rounded-xl border border-[var(--shell-border-input)] px-4 py-2 text-sm font-semibold text-[var(--shell-text)] hover:bg-[var(--shell-page)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--shell-accent)]">+ Add data</summary>
    <ul className={`absolute right-0 z-40 mt-2 w-64 rounded-xl border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-1 shadow-lg ${gold ? "" : "[&>li:nth-child(2)]:hidden"} ${property ? "" : "[&>li:nth-child(3)]:hidden"}`}
      onKeyDown={event => { if (event.key === "Escape" && details.current) { details.current.open = false; details.current.querySelector("summary")?.focus(); } }}
      onClickCapture={event => {
        const link = event.target instanceof Element ? event.target.closest("a") : null;
        if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        if (details.current) details.current.open = false;
        if (link.getAttribute("href") === paths.import(member)) { event.preventDefault(); openImport(member); }
      }}>
      <AddDataMenuItems memberId={member} />
    </ul>
  </details>;
}
