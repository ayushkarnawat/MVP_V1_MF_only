import {
  vaultAutomaticFixtures,
  vaultChoiceFixtures,
  vaultDeleteFixtures,
  vaultFixtures,
  vaultForwardingFixtures,
  vaultForwardingSettingsFixture,
  vaultOverdueFixture,
  vaultOwnerFixtures,
  vaultPasswordFixture,
  vaultPlanFixtures,
  vaultRejectedFixture,
  vaultTutorialFixtures,
  vaultUploadFixtures,
  vaultViewerFixture,
  vaultWaysFixtures,
} from "@/features/mutual-funds/fixtures/vaultFixtures";
import { DeleteDialog } from "@/features/mutual-funds/vault/DeleteDialog";
import { DocumentViewer } from "@/features/mutual-funds/vault/DocumentViewer";
import { ForwardingSettingsDrawer } from "@/features/mutual-funds/vault/ForwardingSettingsDrawer";
import { ForwardingSetupDrawer } from "@/features/mutual-funds/vault/ForwardingSetupDrawer";
import { GetStatementsDialog } from "@/features/mutual-funds/vault/GetStatementsDialog";
import { HowStatementsReachYou } from "@/features/mutual-funds/vault/HowStatementsReachYou";
import { MakeAutomaticDialog } from "@/features/mutual-funds/vault/MakeAutomaticDialog";
import { OverdueChecklist } from "@/features/mutual-funds/vault/OverdueChecklist";
import { PasswordDialog } from "@/features/mutual-funds/vault/PasswordDialog";
import { RejectedWhyDialog } from "@/features/mutual-funds/vault/RejectedWhyDialog";
import { RequestPlanDrawer } from "@/features/mutual-funds/vault/RequestPlanDrawer";
import { UploadDrawer } from "@/features/mutual-funds/vault/UploadDrawer";
import { VaultPage } from "@/features/mutual-funds/vault/VaultPage";
import { VaultTutorialDialog } from "@/features/mutual-funds/vault/VaultTutorialDialog";
import { WhoseIsThisDialog } from "@/features/mutual-funds/vault/WhoseIsThisDialog";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const noop = () => {};
const asyncNoop = async () => {};
const VAULT_PATH = "/portfolio/mutual-funds/vault";
const BY_FOLIO_PATH = "/portfolio/mutual-funds/vault/by-folio";

const getPreviewBlob = async () => new Blob(["%PDF-1.4"], { type: "application/pdf" });
const readStubFile = async () => vaultUploadFixtures.read.files[0];
const createMemberStub = async () => ({ id: "kavya" });
const inboxStub = async () => vaultForwardingSettingsFixture;

export const cases: FidelityCase[] = [
  // Set 05 — Vault: documents
  {
    id: "05/01",
    set: "05",
    state: 1,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/02",
    set: "05",
    state: 2,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "05/03",
    set: "05",
    state: 3,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.firstVisit} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/04",
    set: "05",
    state: 4,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <DocumentViewer
            data={vaultViewerFixture}
            open
            getFile={getPreviewBlob}
            onDownload={noop}
            onMove={noop}
            onDelete={noop}
            onClose={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/05",
    set: "05",
    state: 5,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.drop}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/06",
    set: "05",
    state: 6,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.read}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/07",
    set: "05",
    state: 7,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.locked}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/08",
    set: "05",
    state: 8,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.unreadable}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/09",
    set: "05",
    state: 9,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <WhoseIsThisDialog
            data={vaultOwnerFixtures.unmatched}
            createMember={createMemberStub}
            assign={asyncNoop}
            onDelete={asyncNoop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/10",
    set: "05",
    state: 10,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <DeleteDialog data={vaultDeleteFixtures.single} onDelete={asyncNoop} onClose={noop} />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "05/11",
    set: "05",
    state: 11,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.created} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },

  // Set VF — Vault: forwarding address (R2)
  {
    id: "VF/01",
    set: "VF",
    state: 1,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <ForwardingSetupDrawer
            data={vaultForwardingFixtures.address}
            open
            getInbox={inboxStub}
            onClose={noop}
            onGetStatements={noop}
            onWatchTutorial={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/02",
    set: "VF",
    state: 2,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <ForwardingSetupDrawer
            data={vaultForwardingFixtures.waiting}
            open
            getInbox={inboxStub}
            onClose={noop}
            onGetStatements={noop}
            onWatchTutorial={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/03",
    set: "VF",
    state: 3,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <ForwardingSetupDrawer
            data={vaultForwardingFixtures.code}
            open
            getInbox={inboxStub}
            onClose={noop}
            onGetStatements={noop}
            onWatchTutorial={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/04",
    set: "VF",
    state: 4,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <ForwardingSetupDrawer
            data={vaultForwardingFixtures.filter}
            open
            getInbox={inboxStub}
            onClose={noop}
            onGetStatements={noop}
            onWatchTutorial={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/05",
    set: "VF",
    state: 5,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <ForwardingSetupDrawer
            data={vaultForwardingFixtures.done}
            open
            getInbox={inboxStub}
            onClose={noop}
            onGetStatements={noop}
            onWatchTutorial={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/06",
    set: "VF",
    state: 6,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.inbox} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/07",
    set: "VF",
    state: 7,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.inbox} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <PasswordDialog data={vaultPasswordFixture} onUnlock={asyncNoop} onSkip={noop} />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VF/08",
    set: "VF",
    state: 8,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <ForwardingSettingsDrawer
            data={vaultForwardingSettingsFixture}
            onUpdate={inboxStub}
            onRotate={inboxStub}
            onClose={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },

  // Set VR — Vault: request from the registrar (R1)
  {
    id: "VR/01",
    set: "VR",
    state: 1,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <GetStatementsDialog data={vaultChoiceFixtures.choose} onChoose={noop} />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VR/02",
    set: "VR",
    state: 2,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <RequestPlanDrawer
            data={vaultPlanFixtures.forwardingOn}
            copyText={asyncNoop}
            openRegistrar={noop}
            createRequest={asyncNoop}
            onMakeAutomatic={noop}
          />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VR/03",
    set: "VR",
    state: 3,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <VaultTutorialDialog data={vaultTutorialFixtures.cams} onClose={noop} />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VR/05",
    set: "VR",
    state: 5,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <VaultTutorialDialog data={vaultTutorialFixtures.reducedMotion} reducedMotion onClose={noop} />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VR/06",
    set: "VR",
    state: 6,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.waiting} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VR/07",
    set: "VR",
    state: 7,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.overdue} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VR/08",
    set: "VR",
    state: 8,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.arrived} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: BY_FOLIO_PATH },
      ),
  },

  // Set VS — Vault: get statements, all four ways (R1 to R3)
  {
    id: "VS/01",
    set: "VS",
    state: 1,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <GetStatementsDialog data={vaultChoiceFixtures.choose} onChoose={noop} />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/02",
    set: "VS",
    state: 2,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.drop}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/03",
    set: "VS",
    state: 3,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.gaps}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/04",
    set: "VS",
    state: 4,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <RequestPlanDrawer
            data={vaultPlanFixtures.forwardingOn}
            copyText={asyncNoop}
            openRegistrar={noop}
            createRequest={asyncNoop}
            onMakeAutomatic={noop}
          />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/05",
    set: "VS",
    state: 5,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <MakeAutomaticDialog
            forwarding_enabled={vaultAutomaticFixtures.forwardingOn.forwarding_enabled}
            onSetUp={noop}
            onClose={noop}
          />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/06",
    set: "VS",
    state: 6,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.setup} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/07",
    set: "VS",
    state: 7,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.setupDone} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/08",
    set: "VS",
    state: 8,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.byFolio} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <GetStatementsDialog data={vaultChoiceFixtures.oneFolio} onChoose={noop} />
        </>,
        { path: BY_FOLIO_PATH },
      ),
  },
  {
    id: "VS/09",
    set: "VS",
    state: 9,
    render: () =>
      withApp(
        <HowStatementsReachYou
          data={vaultWaysFixtures.forwardingOn}
          onRequest={noop}
          onManageForwarding={noop}
        />,
        { path: BY_FOLIO_PATH },
      ),
  },

  // Set VX — Vault: more scenarios
  {
    id: "VX/01",
    set: "VX",
    state: 1,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.casHelp} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/02",
    set: "VX",
    state: 2,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <UploadDrawer
            data={vaultUploadFixtures.mixedCas}
            members={vaultFixtures.all.members}
            onRead={readStubFile}
            onSave={asyncNoop}
            onConsent={asyncNoop}
            onRequestMissing={noop}
            setPendingImportFile={noop}
            navigateToImport={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/03",
    set: "VX",
    state: 3,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.cas} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/04",
    set: "VX",
    state: 4,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.activity} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <PasswordDialog data={vaultPasswordFixture} onUnlock={asyncNoop} onSkip={noop} />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/05",
    set: "VX",
    state: 5,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.activity} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <RejectedWhyDialog data={vaultRejectedFixture} onClose={noop} />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/06",
    set: "VX",
    state: 6,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <WhoseIsThisDialog
            data={vaultOwnerFixtures.addKavya}
            createMember={createMemberStub}
            assign={asyncNoop}
            onDelete={asyncNoop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/07",
    set: "VX",
    state: 7,
    render: () =>
      withApp(
        <VaultPage data={vaultFixtures.storage} onUpload={noop} onGetStatements={noop} onRetry={noop} />,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/08",
    set: "VX",
    state: 8,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.all} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <DeleteDialog data={vaultDeleteFixtures.bulk} onDelete={asyncNoop} onClose={noop} />
        </>,
        { path: VAULT_PATH },
      ),
  },
  {
    id: "VX/09",
    set: "VX",
    state: 9,
    render: () =>
      withApp(
        <>
          <VaultPage data={vaultFixtures.overdue} onUpload={noop} onGetStatements={noop} onRetry={noop} />
          <OverdueChecklist
            data={vaultOverdueFixture}
            onCancel={noop}
            onUpload={noop}
            onRequestAgain={noop}
          />
        </>,
        { path: VAULT_PATH },
      ),
  },
];
