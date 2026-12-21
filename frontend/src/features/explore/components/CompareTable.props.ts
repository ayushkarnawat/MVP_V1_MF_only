import type { CompareResult } from "../types";
export type CompareTableProps = {
  data: CompareResult;
  categoryNames: Readonly<Record<string, string>>;
  onRemove: (schemeId: string) => void;
};
