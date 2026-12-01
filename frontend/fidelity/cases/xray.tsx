import { useState } from "react";
import { MutualFundsFrame } from "../../src/features/mutual-funds/frame/MutualFundsFrame";
import { ByFundStrip } from "../../src/features/mutual-funds/holdings/ByFundStrip";
import { ByFundTable } from "../../src/features/mutual-funds/holdings/ByFundTable";
import { HoldingsViewSwitch } from "../../src/features/mutual-funds/holdings/HoldingsViewSwitch";
import type { Load } from "../../src/features/mutual-funds/types";
import { XrayView } from "../../src/features/mutual-funds/xray/XrayView";
import {
  fxAnotherFund,
  fxDebtInTop3,
  fxEquityDefault,
  fxExposure,
  fxHoldingsNotAvailable,
  fxLoading,
  fxMemberPriya,
  fxNoChanges,
  fxOneMonth,
  fxRenamedDemerged,
  fxSectorFocus,
} from "../../src/features/mutual-funds/xray/fixtures/xrayFixtures";
import type { FundXray, XrayMode } from "../../src/features/mutual-funds/xray/xrayTypes";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const XRAY_PATH = "/portfolio/mutual-funds/holdings/x-ray";
const HOLDINGS_PATH = "/portfolio/mutual-funds/holdings";

const loaded = (data: FundXray): Load<FundXray> => ({
  status: "data",
  data,
  retry: noop,
});

function xrayProps(
  data: Load<FundXray>,
  selectedFundId: string | null,
  mode: XrayMode = "funds",
  sectorFocus = false,
) {
  return {
    data,
    selectedFundId,
    mode,
    sectorFocus,
    onSelectFund: noop,
    onModeChange: noop,
    onSectorFocusChange: noop,
  };
}

function SectorFocusCase() {
  const [sectorFocus, setSectorFocus] = useState(false);
  return (
    <XrayView
      {...xrayProps(loaded(fxSectorFocus), "alpha", "funds", sectorFocus)}
      onSectorFocusChange={setSectorFocus}
    />
  );
}

export const cases: FidelityCase[] = [
  {
    id: "XR/01",
    set: "XR",
    state: 1,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxEquityDefault), "alpha")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/02",
    set: "XR",
    state: 2,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxAnotherFund), "crest")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/03",
    set: "XR",
    state: 3,
    clicks: ['[data-testid="mf-xr-heat-cell"]'],
    render: () => withApp(<SectorFocusCase />, { path: XRAY_PATH }),
  },
  {
    id: "XR/04",
    set: "XR",
    state: 4,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxExposure), "alpha", "exposure")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/05",
    set: "XR",
    state: 5,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxMemberPriya), "echo")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/06",
    set: "XR",
    state: 6,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxNoChanges), "beacon")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/07",
    set: "XR",
    state: 7,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxHoldingsNotAvailable), "crest")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/08",
    set: "XR",
    state: 8,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxOneMonth), "beacon")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/09",
    set: "XR",
    state: 9,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxRenamedDemerged), "alpha")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/10",
    set: "XR",
    state: 10,
    render: () => withApp(<XrayView {...xrayProps(loaded(fxDebtInTop3), "alpha")} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/11",
    set: "XR",
    state: 11,
    render: () => withApp(<XrayView {...xrayProps(fxLoading, null)} />, { path: XRAY_PATH }),
  },
  {
    id: "XR/12",
    set: "XR",
    state: 12,
    render: () =>
      withApp(
        <div>
          <div style={{ marginBottom: 16 }}>
            <HoldingsViewSwitch view="by-fund" onViewChange={noop} />
          </div>
          <ByFundStrip data={loaded(fxEquityDefault)} />
          <ByFundTable xray={fxEquityDefault} />
        </div>,
        { path: HOLDINGS_PATH },
      ),
  },
  {
    id: "TP/02",
    set: "TP",
    state: 2,
    render: () =>
      withApp(
        <MutualFundsFrame tab="holdings">
          <div style={{ marginBottom: 16 }}>
            <HoldingsViewSwitch view="x-ray" onViewChange={noop} />
          </div>
          <XrayView {...xrayProps(loaded(fxEquityDefault), "alpha")} />
        </MutualFundsFrame>,
        { path: XRAY_PATH },
      ),
  },
];
