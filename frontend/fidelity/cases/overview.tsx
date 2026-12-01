import { useEffect } from "react";
import * as fx from "../../src/features/mutual-funds/fixtures/synopsis";
import { NoStatementsPrompt } from "../../src/features/mutual-funds/overview/NoStatementsPrompt";
import { SynopsisBand } from "../../src/features/mutual-funds/overview/SynopsisBand";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const PATH = "/portfolio/mutual-funds";

function FullListCase() {
  useEffect(() => {
    const btn = document.querySelector<HTMLButtonElement>('[data-testid="mf-01-small-more"]');
    btn?.click();
  }, []);

  return <SynopsisBand {...fx.fullList} onRetry={noop} onUpdateMember={noop} />;
}

export const cases: FidelityCase[] = [
  {
    id: "OV/01",
    set: "OV",
    state: 1,
    render: () =>
      withApp(<SynopsisBand {...fx.familyView} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/02",
    set: "OV",
    state: 2,
    render: () => withApp(<FullListCase />, { path: PATH }),
  },
  {
    id: "OV/03",
    set: "OV",
    state: 3,
    render: () =>
      withApp(<SynopsisBand {...fx.onePriya} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/04",
    set: "OV",
    state: 4,
    render: () =>
      withApp(<SynopsisBand {...fx.casAndMfCentral} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/05",
    set: "OV",
    state: 5,
    render: () =>
      withApp(<SynopsisBand {...fx.priyaMfCentralOnly} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/06",
    set: "OV",
    state: 6,
    render: () =>
      withApp(<SynopsisBand {...fx.staleAsha} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/07",
    set: "OV",
    state: 7,
    render: () =>
      withApp(<SynopsisBand {...fx.lowCoverage} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/08",
    set: "OV",
    state: 8,
    render: () =>
      withApp(<SynopsisBand {...fx.noSmallRahul} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/09",
    set: "OV",
    state: 9,
    render: () =>
      withApp(<SynopsisBand {...fx.singleFundAsha} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/10",
    set: "OV",
    state: 10,
    render: () =>
      withApp(<SynopsisBand {...fx.loading} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
  {
    id: "OV/11",
    set: "OV",
    state: 11,
    render: () =>
      withApp(
        <NoStatementsPrompt
          member={fx.meeraNoStatements.member}
          flagOn={fx.meeraNoStatements.flagOn}
          openImport={noop}
          onFetchMfCentral={noop}
        />,
        { path: PATH },
      ),
  },
  {
    id: "OV/12",
    set: "OV",
    state: 12,
    render: () =>
      withApp(<SynopsisBand {...fx.bottomOfPage} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
  },
];
