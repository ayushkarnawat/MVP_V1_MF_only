import { StrictMode, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import "../src/index.css";
import "../src/shell/theme/shell-tokens.css";
import type { FidelityCase } from "./types";

const caseModules = import.meta.glob<{ cases?: FidelityCase[] }>("./cases/*.tsx", { eager: true });

const allCases: FidelityCase[] = Object.values(caseModules)
  .flatMap((mod) => mod.cases ?? [])
  .sort((a, b) => a.set.localeCompare(b.set) || a.state - b.state);

const params = new URLSearchParams(window.location.search);
const listMode = params.get("list") === "1";
const caseId = params.get("case");
const theme = params.get("theme") === "dark" ? "dark" : "light";

try {
  localStorage.setItem("unifolio_theme", theme);
} catch {
  // Ignore storage restrictions.
}
document.documentElement.setAttribute("data-theme", theme);

const sleep = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms));

async function waitForSelector(root: HTMLElement, selector: string, timeoutMs = 2000): Promise<HTMLElement | null> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const el = root.querySelector<HTMLElement>(selector) ?? document.querySelector<HTMLElement>(selector);
    if (el) return el;
    await sleep(30);
  }
  return null;
}

function CaseStage({ match, missingId }: { match?: FidelityCase; missingId: string | null }) {
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    const root = rootRef.current;
    if (!root) return;
    root.removeAttribute("data-ready");

    async function runClicks() {
      await sleep(50);
      if (match?.clicks && match.clicks.length > 0 && root) {
        for (const selector of match.clicks) {
          if (cancelled) return;
          const target = await waitForSelector(root, selector);
          if (cancelled) return;
          target?.click();
          await sleep(300);
        }
      }
      if (!cancelled && root) {
        root.setAttribute("data-ready", "true");
      }
    }

    void runClicks();
    return () => {
      cancelled = true;
    };
  }, [match]);

  return (
    <div id="fidelity-root" ref={rootRef} style={{ width: "1440px" }}>
      {match ? (
        match.render()
      ) : (
        <div data-testid="fidelity-missing">
          {missingId ? `Unknown case: ${missingId}` : "Pass ?case=<set>/<NN> or ?list=1"}
        </div>
      )}
    </div>
  );
}

const rootEl = document.getElementById("root")!;

if (listMode) {
  createRoot(rootEl).render(
    <pre id="fidelity-list">{JSON.stringify(allCases.map((c) => c.id))}</pre>,
  );
} else {
  const match = allCases.find((c) => c.id === caseId);
  createRoot(rootEl).render(
    <StrictMode>
      <CaseStage match={match} missingId={caseId} />
    </StrictMode>,
  );
}
