import { exploreHomeV3Copy } from "../exploreCopy";
import type { CategoryGroupTabsProps } from "./CategoryGroupTabs.props";
import { FilterChips } from "./FilterChips";

export function CategoryGroupTabs({ groups, value, onChange }: CategoryGroupTabsProps) {
  const options = groups.map((group) => ({ value: group.key, label: group.name }));
  return (
    <FilterChips
      options={options}
      value={[value]}
      onChange={(next) => {
        if (next[0]) onChange(next[0]);
      }}
      ariaLabel={exploreHomeV3Copy.groups}
      exclusive
    />
  );
}
