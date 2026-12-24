import * as fx from "../../src/features/mutual-funds/fixtures/synopsis";
import { NoStatementsPrompt } from "../../src/features/mutual-funds/overview/NoStatementsPrompt";
import { SynopsisBand } from "../../src/features/mutual-funds/overview/SynopsisBand";
import { SipTimeline } from "../../src/features/mutual-funds/overview/SipTimeline";
import type { SipMonthlyRow, SipRow } from "../../src/features/mutual-funds/types";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const PATH = "/portfolio/mutual-funds";

// Stopped SIPs (24 Dec 2026): invented rows for the drawings in SP-4 and SP-5 of the plan.
const sip = (scheme_id: string, scheme_name: string, household_member_name: string, sip_date: string, sip_amount: string, next_due_date: string, status: "active" | "stopped"): SipRow => ({
  scheme_id, scheme_name, household_member_id: household_member_name, household_member_name, sip_date, sip_amount, next_due_date, status,
});
const SIPS: SipRow[] = [
  sip("a", "ELSS Tax Saver Fund", "Asha", "2026-11-10", "3300.00", "2026-12-10", "active"),
  sip("b", "Mid Cap Growth Fund", "Rahul", "2026-07-15", "2500.00", "2026-08-15", "stopped"),
  sip("c", "Nifty 50 Index Fund", "Asha", "2026-08-05", "5000.00", "2026-09-05", "stopped"),
];
const MONTH: SipMonthlyRow[] = [
  { scheme_id: "d", scheme_name: "Flexi Cap Fund", household_member_id: "Rahul", household_member_name: "Rahul", date: "2026-12-05", amount: "4000.00", expected: false },
  { scheme_id: "a", scheme_name: "ELSS Tax Saver Fund", household_member_id: "Asha", household_member_name: "Asha", date: "2026-12-10", amount: "3300.00", expected: true },
];

function sipCase(state: number, tab: number, month: SipMonthlyRow[]): FidelityCase {
  return {
    id: `OV/${state}`,
    set: "OV",
    state,
    clicks: [`[role="tablist"] [role="tab"]:nth-of-type(${tab})`],
    render: () => {
      const realFetch = window.fetch.bind(window);
      window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
        return url.includes("/sips/monthly") ? Response.json({ sips: month }) : realFetch(input, init);
      };
      return withApp(<SipTimeline sips={{ status: "data", data: SIPS, retry: noop }} />, { path: PATH });
    },
  };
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
    clicks: ['[data-testid="mf-01-small-more"]'],
    render: () =>
      withApp(<SynopsisBand {...fx.fullList} onRetry={noop} onUpdateMember={noop} />, { path: PATH }),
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
  sipCase(13, 2, MONTH),
  sipCase(14, 2, []),
  sipCase(15, 3, MONTH),
];
