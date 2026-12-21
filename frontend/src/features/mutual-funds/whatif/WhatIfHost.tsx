import { useMemo } from "react";
import { useScope } from "../../../shell/scope/ScopeContext";
import { useAppNavigate } from "../../../shell/nav/useAppNavigate";
import { MutualFundsFrame } from "../frame/MutualFundsFrame";
import { WhatIfPage } from "./WhatIfPage";
import { emptyWhatIfResponse } from "./useWhatIf";
import { draftDefaults } from "./whatIfLogic";
import type { WhatIfScreenData } from "./whatIfTypes";

export function WhatIfHost() {
  const scope = useScope();
  const navigate = useAppNavigate();
  const initial = useMemo<WhatIfScreenData>(() => {
    const member = scope.viewMode === "member" ? scope.members.find(member => member.id === scope.memberId) ?? null : null;
    return { step: "sell", member, members: scope.members, scope: member?.id ?? "family",
      draft: { ...draftDefaults(), memberId: member?.id ?? null },
      request: { member_id: member?.id ?? "", sells: [], buys: [], keep_cagr: null, switch_cagr: null, horizon_years: 10,
        overrides: draftDefaults().overrides, sale_date: null }, response: emptyWhatIfResponse() };
  }, [scope.viewMode, scope.memberId, scope.members]);
  return <MutualFundsFrame tab="what-if"><WhatIfPage key={`${scope.userId}:${scope.scopeKey}`} {...initial} live navigate={navigate} /></MutualFundsFrame>;
}
