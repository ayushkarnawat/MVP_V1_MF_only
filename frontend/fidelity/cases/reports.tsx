import { CreateTaxReportDialog } from "../../src/components/reports/CreateTaxReportDialog";
import { JournalExportDrawer } from "../../src/components/reports/JournalExportDrawer";
import { ReportKindCards } from "../../src/components/reports/ReportKindCards";
import { ReportProgress } from "../../src/components/reports/ReportProgress";
import { ReportRowMenu } from "../../src/components/reports/ReportRowMenu";
import { WhatIfReportDrawer } from "../../src/components/reports/WhatIfReportDrawer";
import * as rfx from "../../src/components/reports/fixtures/reportsFixtures";
import { ExportDialog } from "../../src/features/export/ExportDialog";
import type { WhatIfRequest, WhatIfResult } from "../../src/features/mutual-funds/whatif/whatIfTypes";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const TAX_PATH = "/portfolio/mutual-funds/tax-and-gains";
const VAULT_PATH = "/portfolio/mutual-funds/vault?view=created";
const JOURNAL_PATH = "/portfolio/mutual-funds/journal";
const WHATIF_PATH = "/portfolio/mutual-funds/what-if";

const exportBaseProps = {
  open: true,
  onOpenChange: noop,
  stage: "choose" as const,
  members: rfx.members,
  onStart: noop,
  onCancel: noop,
  onKeepWorking: noop,
  progress: { subtitle: "", percent: 0, rows: [] },
  ready: { fileName: "", chips: [] },
  onDownloadAgain: noop,
  onExportAnother: noop,
  onDone: noop,
  failed: { code: null, canTryFewer: false, canExportMember: false },
  onTryAgain: noop,
  onFewerSections: noop,
  onPrintInstead: noop,
  onExportMember: noop,
  onClose: noop,
};

export const cases: FidelityCase[] = [
  {
    id: "RX/01",
    set: "RX",
    state: 1,
    render: () =>
      withApp(
        <ExportDialog
          {...exportBaseProps}
          currentTab="overview"
          defaults={{ who: "family", preset: "full", showFolios: false }}
        />,
        { path: "/portfolio/mutual-funds" },
      ),
  },
  {
    id: "RX/02",
    set: "RX",
    state: 2,
    render: () =>
      withApp(
        <ExportDialog
          {...exportBaseProps}
          currentTab="tax-and-gains"
          defaults={{ who: "family", preset: "tab", showFolios: false }}
        />,
        { path: TAX_PATH },
      ),
  },
  {
    id: "RX/04",
    set: "RX",
    state: 4,
    render: () =>
      withApp(<CreateTaxReportDialog {...rfx.taxReport} onClose={noop} />, { path: TAX_PATH }),
  },
  {
    id: "RX/05",
    set: "RX",
    state: 5,
    render: () =>
      withApp(
        <ReportProgress
          stage="creating"
          progress={rfx.jobPriya2of3}
          saved={null}
          taxYear={rfx.taxReport.taxYear}
          ruleVersion={rfx.taxReport.ruleVersion}
          aboutSeconds={30}
          onCancel={noop}
          onDownloadAgain={noop}
          onDone={noop}
          onTryAgain={noop}
        />,
        { path: TAX_PATH },
      ),
  },
  {
    id: "RX/06",
    set: "RX",
    state: 6,
    render: () =>
      withApp(
        <ReportProgress
          stage="saved"
          progress={rfx.jobPriya2of3}
          saved={rfx.saved}
          onCancel={noop}
          onDownloadAgain={noop}
          onDone={noop}
          onTryAgain={noop}
        />,
        { path: TAX_PATH },
      ),
  },
  {
    id: "RX/07",
    set: "RX",
    state: 7,
    render: () =>
      withApp(
        <div className="flex flex-col gap-4 p-6">
          <ReportKindCards />
          <div className="flex justify-end">
            <ReportRowMenu
              documentId="00000000-0000-4000-8000-000000000012"
              onView={noop}
              onDownload={noop}
              onRename={noop}
              onDelete={noop}
            />
          </div>
        </div>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "RX/08",
    set: "RX",
    state: 8,
    render: () =>
      withApp(<JournalExportDrawer open {...rfx.view18} onClose={noop} />, { path: JOURNAL_PATH }),
  },
  {
    id: "RX/09",
    set: "RX",
    state: 9,
    render: () =>
      withApp(
        <WhatIfReportDrawer
          open
          member={rfx.whatIfReport.member}
          request={rfx.whatIfReport.request as unknown as WhatIfRequest}
          response={rfx.whatIfReport.response as unknown as WhatIfResult}
          monthLabel={rfx.whatIfReport.monthLabel}
          onClose={noop}
        />,
        { path: WHATIF_PATH },
      ),
  },
];
