import { Component, type ReactNode } from "react";
import { adminErrorCopy } from "./adminErrorCopy";

interface Props { children: ReactNode }
interface State { failed: boolean; detail: string }

// Keeps a render crash in one admin page from blanking the whole site: the sidebar
// and top bar stay usable. AdminShell keys this by path, so moving to another page
// clears the error. It is also used once around the whole app (main.tsx), so a crash
// outside the page area shows text instead of a white screen.
export class AdminErrorBoundary extends Component<Props, State> {
  state: State = { failed: false, detail: "" };

  static getDerivedStateFromError(error: unknown): State {
    // Staff-only site: showing the technical message lets a screenshot name the cause.
    const detail = error instanceof Error ? `${error.name}: ${error.message}` : String(error);
    return { failed: true, detail: detail.slice(0, 300) };
  }

  render() {
    if (this.state.failed) {
      return (
        <div role="alert" className="ufa-hint ufa-hint-err" data-testid="mf-ad-page-error">
          {adminErrorCopy.message}
          {this.state.detail && <pre data-testid="mf-ad-page-error-detail">{this.state.detail}</pre>}
        </div>
      );
    }
    return this.props.children;
  }
}
