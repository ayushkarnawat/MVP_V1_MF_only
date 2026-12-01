import { StrictMode } from "react";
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

const rootEl = document.getElementById("root")!;

if (listMode) {
  createRoot(rootEl).render(
    <pre id="fidelity-list">{JSON.stringify(allCases.map((c) => c.id))}</pre>,
  );
} else {
  const match = allCases.find((c) => c.id === caseId);
  createRoot(rootEl).render(
    <StrictMode>
      <div id="fidelity-root" style={{ width: "1440px" }}>
        {match ? (
          match.render()
        ) : (
          <div data-testid="fidelity-missing">
            {caseId ? `Unknown case: ${caseId}` : "Pass ?case=<set>/<NN> or ?list=1"}
          </div>
        )}
      </div>
    </StrictMode>,
  );
}
