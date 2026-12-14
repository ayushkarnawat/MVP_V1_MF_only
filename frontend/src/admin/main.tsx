import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "../index.css";
// The admin build does not load the customer shell, so it must load the tokens its own styles use
// (--shell-accent, --shell-border-input, --shell-text-body). Without this the primary buttons are invisible.
import "../shell/theme/shell-tokens.css";
import { AdminApp } from "./AdminApp";
import { AdminErrorBoundary } from "./shell/AdminErrorBoundary";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AdminErrorBoundary>
      <AdminApp />
    </AdminErrorBoundary>
  </StrictMode>,
);
