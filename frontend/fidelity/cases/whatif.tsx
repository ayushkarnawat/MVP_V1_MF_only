import {
  assumptionsEmpty,
  blockedUnits,
  comparePdf,
  costsPdf,
  exitLoadUnknown,
  replacementCrestDelta,
  sellStepBeacon,
} from "@/features/mutual-funds/fixtures/whatIfFixtures";
import { WhatIfPage } from "@/features/mutual-funds/whatif/WhatIfPage";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const PATH = "/portfolio/mutual-funds/what-if";

export const cases: FidelityCase[] = [
  {
    id: "03/01",
    set: "03",
    state: 1,
    render: () => withApp(<WhatIfPage {...sellStepBeacon} onRetry={noop} />, { path: PATH }),
  },
  {
    id: "03/02",
    set: "03",
    state: 2,
    render: () => withApp(<WhatIfPage {...replacementCrestDelta} onRetry={noop} />, { path: PATH }),
  },
  {
    id: "03/03",
    set: "03",
    state: 3,
    render: () => withApp(<WhatIfPage {...costsPdf} onRetry={noop} />, { path: PATH }),
  },
  {
    id: "03/04",
    set: "03",
    state: 4,
    render: () => withApp(<WhatIfPage {...exitLoadUnknown} onRetry={noop} />, { path: PATH }),
  },
  {
    id: "03/05",
    set: "03",
    state: 5,
    render: () => withApp(<WhatIfPage {...blockedUnits} onRetry={noop} />, { path: PATH }),
  },
  {
    id: "03/06",
    set: "03",
    state: 6,
    render: () => withApp(<WhatIfPage {...assumptionsEmpty} onRetry={noop} />, { path: PATH }),
  },
  {
    id: "03/07",
    set: "03",
    state: 7,
    render: () => withApp(<WhatIfPage {...comparePdf} onRetry={noop} onSaveReport={noop} />, { path: PATH }),
  },
];
