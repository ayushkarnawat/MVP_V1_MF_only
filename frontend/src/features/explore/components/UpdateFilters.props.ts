import type { UpdateFilterKind, UpdateKindCounts } from "../types";

export type UpdateFiltersProps = {
  counts: UpdateKindCounts;
  value: UpdateFilterKind | null;
  onChange: (kind: UpdateFilterKind | null) => void;
};
