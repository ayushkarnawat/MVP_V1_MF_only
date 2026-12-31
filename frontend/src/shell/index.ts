import { createElement, lazy, Suspense } from "react";
import "./theme/shell-tokens.css";
import { useMira } from "../features/mira";
import type { CircleLayerProps } from "../features/mira/circle/CircleLayer";

export { ShellRoot, ShellRoutes } from "./ShellRoot";
export { ScopeContext, ImportContext, useScope, useImport } from "./scope/ScopeContext";
export { ScopeProvider } from "./scope/ScopeProvider";
export type { ScopeValue, ScopeMember, ImportValue } from "./scope/scopeTypes";
export type { ShellRoute } from "./registry/types";
export { buildRegistry, validateRegistry } from "./registry/buildRegistry";
export { AppLink } from "./nav/AppLink";
export { useAppNavigate } from "./nav/useAppNavigate";
export { paths } from "./nav/paths";
export { resolveRoute, modeOf, rowOf, activeRowId, finalRoute } from "./nav/resolve";
export { rememberBack, readBack, shouldRemember } from "./nav/modeMemory";
export { shouldResetScope } from "./scope/resetRule";
export { Sidebar } from "./layout/Sidebar";
export { TopBar } from "./layout/TopBar";
export { FamilySelector } from "./layout/FamilySelector";
export { AppLayout } from "./layout/AppLayout";
export { FocusLayout } from "./layout/FocusLayout";
export { PageLayout } from "./layout/PageLayout";
export type { PageLayoutProps } from "./layout/PageLayout";
export { PageState } from "./layout/PageState";
export type { PageStateProps } from "./layout/PageState";
export { default as PlaceholderPage } from "./layout/PlaceholderPage";
export { default as NotFoundPage } from "./layout/NotFoundPage";
export { MiraProvider, useMira, BriefingCard, MiraErrorBoundary } from "../features/mira";
export const LivesView = lazy(() => import("../features/mira/lives/LivesView").then(m => ({ default: m.LivesView })));

const LazyCircleLayer = lazy(() =>
  import("../features/mira/circle/CircleLayer").then(m => ({ default: m.CircleLayer })),
);

export function CircleLayer(props: CircleLayerProps) {
  const { status } = useMira();
  if (!status?.enabled) return null;
  return createElement(
    Suspense,
    { fallback: null },
    createElement(LazyCircleLayer, props),
  );
}

export type { CircleLayerProps };
export const MiraSettings = lazy(() => import("../features/mira/settings/MiraSettings").then(m => ({ default: m.MiraSettings })));
