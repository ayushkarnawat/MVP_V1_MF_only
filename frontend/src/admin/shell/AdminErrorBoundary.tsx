import { Component, type ReactNode } from "react";
import { adminErrorCopy } from "./adminErrorCopy";

interface Props { children: ReactNode }
interface State { failed: boolean }

// Keeps a render crash in one admin page from blanking the whole site: the sidebar
// and top bar stay usable. AdminShell keys this by path, so moving to another page
// clears the error.
export class AdminErrorBoundary extends Component<Props, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return (
        <div role="alert" className="ad-hint ad-hint-err" data-testid="mf-ad-page-error">
          {adminErrorCopy.message}
        </div>
      );
    }
    return this.props.children;
  }
}
