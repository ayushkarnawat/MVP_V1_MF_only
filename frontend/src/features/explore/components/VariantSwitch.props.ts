import type { FundVariant } from "@/features/individual-fund/types";

export type Variant = FundVariant;

export interface VariantSwitchProps {
  variants: Variant[];
  current: string;
  onSelect: (schemeId: string) => void;
}
