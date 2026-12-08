export type CompareAddFundProps = {
  selectedIds: readonly string[];
  full: boolean;
  onAdd: (schemeId: string) => void;
};
