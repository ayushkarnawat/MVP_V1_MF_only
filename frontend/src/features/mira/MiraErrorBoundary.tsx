import { Component, type ReactNode } from "react";

interface MiraErrorBoundaryProps {
  children: ReactNode;
  fallback: (reset: () => void) => ReactNode;
  onError?: () => void;
}

interface MiraErrorBoundaryState {
  hasError: boolean;
}

export class MiraErrorBoundary extends Component<MiraErrorBoundaryProps, MiraErrorBoundaryState> {
  state: MiraErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): MiraErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch() {
    this.props.onError?.();
  }

  reset = () => {
    this.setState({ hasError: false });
  };

  render() {
    if (this.state.hasError) {
      return this.props.fallback(this.reset);
    }
    return this.props.children;
  }
}
