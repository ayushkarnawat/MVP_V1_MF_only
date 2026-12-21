import type { WatchlistRow as WatchlistRowData } from "../types";
export interface WatchlistRowProps {
  row: WatchlistRowData;
  onAlerts: (schemeId: string, alerts: boolean) => void;
  onRemove: (schemeId: string) => void;
  busy?: boolean;
  selected?: boolean;
  compareDisabled?: boolean;
  onToggleCompare?: (schemeId: string) => void;
}
