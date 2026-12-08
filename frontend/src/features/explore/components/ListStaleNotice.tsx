import type { ListStaleNoticeProps } from "./ListStaleNotice.props";
import { StaleNotice } from "./StaleNotice";

export function ListStaleNotice({ stale, asOf, scopeLabel }: ListStaleNoticeProps) {
  if (!stale || !asOf) {
    return null;
  }

  return <StaleNotice asOf={asOf} scopeLabel={scopeLabel} />;
}
