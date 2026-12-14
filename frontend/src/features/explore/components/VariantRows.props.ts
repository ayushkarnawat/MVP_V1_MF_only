import type { OptionKind } from "../types";
// Provisional packet shape; the backend field now exists but frontend types have not adopted it.
export interface ListVariant {
  scheme_id: string; name: string; amc_name: string; plan: "direct" | "regular" | null;
  option: OptionKind | null; ret_1y: string | null; ret_3y: string | null;
  held: boolean; rank_scope: "this_list" | "other_plan" | "not_ranked";
}
export interface VariantToggleProps {
  count: number; expanded: boolean; onToggle: () => void; controlsId: string; fundName: string;
}
export interface HeldVariantTagProps { plan: "direct" | "regular"; }
export interface VariantRowsProps { id: string; variants: ListVariant[]; columns: ReadonlyArray<string>; showRank: boolean; }
