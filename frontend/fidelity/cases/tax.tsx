import * as fx from "../../src/features/mutual-funds/fixtures/taxGainsFixtures";
import { TaxGainsPage } from "../../src/features/mutual-funds/tax-gains/TaxGainsPage";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const PATH = "/portfolio/mutual-funds/tax-and-gains";

export const cases: FidelityCase[] = [
  {
    id: "07/01",
    set: "07",
    state: 1,
    render: () =>
      withApp(<TaxGainsPage {...fx.report} onRetry={noop} onCreateReport={noop} />, { path: PATH }),
  },
  {
    id: "07/02",
    set: "07",
    state: 2,
    render: () =>
      withApp(<TaxGainsPage {...fx.unknownDates} onRetry={noop} onCreateReport={noop} />, {
        path: PATH,
      }),
  },
  {
    id: "07/03",
    set: "07",
    state: 3,
    render: () =>
      withApp(<TaxGainsPage {...fx.slabNotSet} onRetry={noop} onCreateReport={noop} />, {
        path: PATH,
      }),
  },
  {
    id: "07/04",
    set: "07",
    state: 4,
    render: () =>
      withApp(<TaxGainsPage {...fx.noSales} onRetry={noop} onCreateReport={noop} />, { path: PATH }),
  },
  {
    id: "RX/03",
    set: "RX",
    state: 3,
    render: () =>
      withApp(<TaxGainsPage {...fx.createReportHint} onRetry={noop} onCreateReport={noop} />, {
        path: PATH,
      }),
  },
];
