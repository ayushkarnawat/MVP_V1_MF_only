export interface CategoryGroupTabsProps {
  groups: ReadonlyArray<{ key: string; name: string }>; value: string; onChange: (key: string) => void;
}
