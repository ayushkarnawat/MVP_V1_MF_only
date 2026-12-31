import { useReducedMotion } from "motion/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router";
import { flagEnabled } from "../../../lib/featureFlags";
import { setPendingImportFile } from "../../../lib/pendingImportFile";
import { paths } from "../../../shell/nav/paths";
import { useAppNavigate } from "../../../shell/nav/useAppNavigate";
import { useOptionalImport, useScope } from "../../../shell/scope/ScopeContext";
import { MutualFundsFrame } from "../frame/MutualFundsFrame";
import { ReportKindCards } from "../../../components/reports/ReportKindCards";
import { ReportRowMenu } from "../../../components/reports/ReportRowMenu";
import { ReportProgress } from "../../../components/reports/ReportProgress";
import { renameReport } from "../../../lib/reports/reportsApi";
import { useReportJob } from "../../../lib/reports/useReportJob";
import * as api from "./vaultApi";
import type { VaultInboxItemOut, VaultInboxOut, VaultRequestOut } from "./vaultApiTypes";
import { documentForScreen, planForScreen, storageForScreen, uploadForScreen } from "./vaultAdapters";
import type { VaultDocument, VaultPageData, VaultRequestPlan, VaultUploadData, VaultView, VaultViewerData, VaultRejectedData } from "./vaultTypes";
import { vaultCardBCopy as uploadCopy, vaultCardCCopy as detailCopy, vaultCopy as copy } from "./vaultCopy";
import { VaultPage } from "./VaultPage";
import { UploadDrawer } from "./UploadDrawer";
import { GetStatementsDialog } from "./GetStatementsDialog";
import { RequestPlanDrawer } from "./RequestPlanDrawer";
import { MakeAutomaticDialog } from "./MakeAutomaticDialog";
import { ForwardingSetupDrawer } from "./ForwardingSetupDrawer";
import { ForwardingSettingsDrawer } from "./ForwardingSettingsDrawer";
import { DocumentViewer } from "./DocumentViewer";
import { DeleteDialog } from "./DeleteDialog";
import { PasswordDialog } from "./PasswordDialog";
import { WhoseIsThisDialog } from "./WhoseIsThisDialog";
import { RejectedWhyDialog } from "./RejectedWhyDialog";
import { HowStatementsReachYou } from "./HowStatementsReachYou";
import { OverdueChecklist } from "./OverdueChecklist";
import { VaultTutorialDialog } from "./VaultTutorialDialog";
import { VaultConsentContent } from "./VaultConsentContent";
import { vaultTutorials } from "./vaultTutorials";
import styles from "./vault.module.css";

type Dialog = "member" | "upload" | "choice" | "plan" | "automatic" | "forwarding" | "settings" | "forwarding-consent" | "viewer" | "delete" | "owner" | "password" | "why" | "ways" | "overdue" | "rename" | null;
const emptyUpload: VaultUploadData = { files: [], consent_required: true, error: null, filed: [], gaps: [] };
const emptyPage: VaultPageData = { state: "loading", view: "all", as_of: "", family: "", members: [], forwarding_enabled: false, first_visit: false, cas_help: false, documents: [], folios: [], counts: { have: 0, requested: 0, missing: 0 }, filters: { member: "all", type: "all", fund: "all", year: "all", q: "" }, activity: [], setup: null, storage: null, request: null, cas: null };
const labels: Record<string, string> = { filed: "Filed", needs_password: "Needs password", needs_owner: "Whose is this?", cas_not_kept: "Not kept (a CAS) · Import it", rejected: "Rejected", storage_full: uploadCopy.errors.storage_full, gmail_code: "Gmail's confirmation code" };

export function VaultScreen() {
  const scope = useScope();
  const imports = useOptionalImport();
  const reducedMotion = useReducedMotion() ?? false;
  const navigate = useAppNavigate();
  const location = useLocation();
  const forwarding = flagEnabled(scope, "vault_forwarding");
  const view: VaultView = location.pathname.endsWith("/by-folio") ? "by-folio" : new URLSearchParams(location.search).get("view") === "created" ? "created" : new URLSearchParams(location.search).get("view") === "uploaded" ? "uploaded" : "all";
  const [data, setData] = useState(emptyPage);
  const [revision, setRevision] = useState(0);
  const [dialog, setDialog] = useState<Dialog>(null);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [inbox, setInbox] = useState<VaultInboxOut | null>(null);
  const [requests, setRequests] = useState<VaultRequestOut[]>([]);
  const [consents, setConsents] = useState<api.VaultConsentOut[]>([]);
  const [upload, setUpload] = useState(emptyUpload);
  const [plan, setPlan] = useState<VaultRequestPlan | null>(null);
  const [selected, setSelected] = useState<VaultDocument | null>(null);
  const [item, setItem] = useState<VaultInboxItemOut | null>(null);
  const [viewer, setViewer] = useState<VaultViewerData | null>(null);
  const [deleting, setDeleting] = useState<string[]>([]);
  const [why, setWhy] = useState<VaultRejectedData | null>(null);
  const [title, setTitle] = useState("");
  const [tutorial, setTutorial] = useState<"cams" | "gmail" | null>(null);
  const files = useRef(new Map<string, Blob>());
  const generation = useRef(0);
  const host = useRef<HTMLDivElement>(null);
  const report = useReportJob();
  const refresh = () => setRevision(n => n + 1);
  const close = () => { if (dialog === "upload" && upload.filed.length) refresh(); setDialog(null); setError(false); };
  const perform = async (operation: () => Promise<void>) => {
    setError(false);
    try { await operation(); } catch { setError(true); }
  };
  const toImport = () => {
    const memberId = scope.viewMode === "member" ? scope.memberId ?? undefined : undefined;
    if (imports) imports.openImport(memberId); else navigate(paths.import(memberId));
  };
  const heldImport = async (id: string) => { const file = await api.getHeldCasFile(id); setPendingImportFile(file); toImport(); };

  useEffect(() => {
    const controller = new AbortController(); const version = ++generation.current; const previewFiles = files.current;
    setData(previous => ({ ...previous, state: "loading", view }));
    setDialog(null); setTutorial(null); files.current.clear();
    const member = scope.viewMode === "member" ? scope.memberId ?? undefined : undefined;
    Promise.all([api.listVaultDocuments({ member_id: member }, controller.signal), api.getVaultByFolio(member, controller.signal), api.getVaultStorage(controller.signal), api.listOpenVaultRequests(controller.signal), forwarding ? api.getVaultInbox(controller.signal) : Promise.resolve(null)])
      .then(([documents, folios, storage, open, received]) => {
        if (controller.signal.aborted || version !== generation.current) return;
        setInbox(received); setRequests(open.filter(request => !member || request.member_id === member));
        const openRequests = open.filter(request => !member || request.member_id === member);
        const firstRequest = openRequests[0];
        const cas = received?.items.find(row => row.outcome === "cas_not_kept" && row.held_until && new Date(row.held_until).getTime() > Date.now());
        const docs = documents.map(doc => documentForScreen(doc, scope.members));
        setData({ ...emptyPage, state: "ready", view, documents: docs, members: scope.members,
          family: scope.viewMode === "member" ? scope.members.find(m => m.id === member)?.name ?? "" : copy.family,
          as_of: new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }),
          request: firstRequest ? { id: firstRequest.id, state: firstRequest.status === "overdue" ? "overdue" : "waiting", registrar: firstRequest.registrar === "cams" ? "CAMS" : "KFintech", count: firstRequest.folio_ids.length, ago: firstRequest.requested_at,
            title: firstRequest.status === "overdue" ? detailCopy.overdueTitle.replace("{registrar}", firstRequest.registrar === "cams" ? "CAMS" : "KFintech") : copy.waiting.replace("{n}", String(firstRequest.folio_ids.length)).replace("{Registrar}", firstRequest.registrar === "cams" ? "CAMS" : "KFintech").replace("{ago}", firstRequest.requested_at),
            detail: folios.rows.filter(row => firstRequest.folio_ids.includes(row.folio_id)).map(row => `${row.scheme_name} ${row.folio_masked}`).join(", "),
          } : null,
          cas: cas ? { id: cas.id, registrar: ({ "camsonline.com": "CAMS", "kfintech.com": "KFintech", "nsdl.co.in": "NSDL", "cdslindia.com": "CDSL" } as Record<string, string>)[cas.sender_domain] ?? cas.sender_domain, member: "", detail: copy.forwardedCasHold } : null,
          forwarding_enabled: forwarding, first_visit: documents.length === 0, cas_help: documents.length === 0,
          setup: folios.rows.length ? { done: false, steps: [
            { title: copy.setupTitles[0], detail: uploadCopy.filed.replace("{n}", String(folios.counts.have ?? 0)), state: (folios.counts.have ?? 0) > 0 ? "done" : "current" },
            { title: copy.setupTitles[1], detail: firstRequest ? copy.waiting.replace("{n}", String(firstRequest.folio_ids.length)).replace("{Registrar}", firstRequest.registrar === "cams" ? "CAMS" : "KFintech").replace("{ago}", firstRequest.requested_at) : copy.noneOpen, state: (folios.counts.missing ?? 0) === 0 && !firstRequest ? "done" : "current" },
            ...(forwarding ? [{ title: copy.setupTitles[2], detail: received?.accepting ? copy.on : copy.off, state: received?.accepting ? "done" as const : "todo" as const }] : []),
          ] } : null,
          storage: storageForScreen(storage), counts: { have: folios.counts.have ?? 0, requested: folios.counts.requested ?? 0, missing: folios.counts.missing ?? 0 },
          folios: folios.rows.map(row => ({ id: row.folio_id, member_id: row.member_id, fund: row.scheme_name, folio_masked: row.folio_masked, member_label: scope.members.find(member => member.id === row.member_id)?.name ?? "", registrar: row.registrar ?? "Registrar not known", latest_soa: row.latest_soa, latest_document_id: row.latest_document_id, status: row.status, status_label: row.status === "have" ? "Have" : row.status === "requested" ? "Requested" : "Missing" })),
          activity: (received?.items ?? []).filter(row => row.outcome !== "gmail_code").map(row => ({ id: row.id, when: row.received_at, sender: row.sender_masked, detail: row.subject, outcome: row.outcome as VaultPageData["activity"][number]["outcome"], label: labels[row.outcome] ?? copy.error })),
        });
      }).catch(() => { if (!controller.signal.aborted) setData(previous => ({ ...previous, state: "error" })); });
    return () => { controller.abort(); previewFiles.clear(); };
  }, [scope.memberId, scope.viewMode, scope.userId, scope.members, forwarding, revision, view]);

  useEffect(() => {
    if (!dialog || tutorial) return;
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const first = host.current?.querySelector<HTMLElement>("button, input, select, [tabindex]"); first?.focus();
    const keydown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !busy) { event.preventDefault(); setDialog(null); }
      if (event.key === "Tab") {
        const nodes = [...(host.current?.querySelectorAll<HTMLElement>("button:not(:disabled), input:not(:disabled), select:not(:disabled), [tabindex='0']") ?? [])];
        const firstNode = nodes[0], last = nodes[nodes.length - 1];
        if (event.shiftKey && document.activeElement === firstNode) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); firstNode?.focus(); }
      }
    };
    document.addEventListener("keydown", keydown);
    return () => { document.removeEventListener("keydown", keydown); opener?.focus(); };
  }, [dialog, busy, tutorial]);

  const loadConsents = async (type?: "vault_storing") => { const rows = await api.getVaultConsents(type); setConsents(rows); return rows; };
  const beginUpload = () => void perform(async () => { const rows = await loadConsents("vault_storing"); setUpload({ ...emptyUpload, consent_required: !rows.find(row => row.document_type === "vault_storing")?.accepted }); setDialog("upload"); });
  const beginForwarding = (manage = false) => void perform(async () => {
    if (!forwarding) return;
    const rows = await loadConsents();
    if (!rows.find(row => row.document_type === "vault_storing")?.accepted) { setUpload(emptyUpload); setDialog("forwarding-consent"); }
    else if (!rows.find(row => row.document_type === "vault_forwarding")?.accepted) setDialog("forwarding-consent");
    else { setInbox(await api.ensureVaultInbox({ accepting: true })); setDialog(manage ? "settings" : "forwarding"); }
  });
  const agree = async (type: "vault_storing" | "vault_forwarding") => {
    if (busy) return; const consent = consents.find(row => row.document_type === type); if (!consent) { setError(true); return; }
    setBusy(true);
    try {
      await api.postVaultConsent(type, consent.document_version);
      const next = consents.map(row => row.document_type === type ? { ...row, accepted: true } : row); setConsents(next);
      if (dialog === "upload") setUpload(previous => ({ ...previous, consent_required: false }));
      else if (next.every(row => row.accepted)) { setInbox(await api.ensureVaultInbox({ accepting: true })); setDialog("forwarding"); }
    } catch { setError(true); } finally { setBusy(false); }
  };
  const requestPlan = async (folioId?: string, chosenMember?: string) => {
    if (!folioId && !chosenMember && scope.viewMode === "aggregate" && scope.members.length > 1) { setDialog("member"); return; }
    const memberId = chosenMember ?? data.folios.find(row => row.id === folioId)?.member_id ?? (scope.viewMode === "member" ? scope.memberId : scope.members[0]?.id);
    if (!memberId) return;
    const raw = await api.getVaultRequestPlan(memberId, folioId);
    setPlan(planForScreen(raw, scope.members.find(m => m.id === memberId)?.name ?? "", Boolean(inbox?.accepting))); setDialog("plan");
  };
  const viewDocument = async (id: string) => {
    const doc = data.documents.find(row => row.id === id); if (!doc) return;
    setSelected(doc); setItem(null);
    if (doc.status === "needs_password") { setDialog("password"); return; }
    if (doc.status === "needs_owner") { setDialog("owner"); return; }
    const blob = await api.getVaultDocumentFile(id); files.current.set(id, blob);
    setViewer({ document: doc, member: doc.member_label, period: doc.period_label, date: doc.added_on, filename: doc.title, mime: blob.type as VaultViewerData["mime"], page: 0, pages: 0, size_label: `${Math.ceil(blob.size / 1024)} KB` });
    setDialog("viewer");
  };
  const getFile = useCallback(async (id: string) => files.current.get(id) ?? api.getVaultDocumentFile(id), []);
  const download = async (id: string) => {
    const blob = await api.getVaultDocumentFile(id, true); const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a"); anchor.href = url; const name = data.documents.find(doc => doc.id === id)?.title ?? "document"; const extension = blob.type === "image/png" ? ".png" : blob.type === "image/jpeg" ? ".jpg" : ".pdf";
    anchor.download = /\.(pdf|png|jpe?g)$/i.test(name) ? name : `${name}${extension}`;
    document.body.append(anchor); anchor.click(); anchor.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const activityAction = async (id: string) => {
    const received = inbox?.items.find(row => row.id === id); if (!received) return;
    setItem(received); setSelected(null);
    if (received.outcome === "cas_not_kept") return heldImport(id);
    if (received.outcome === "rejected") {
      const result = await api.getInboxItemWhy(id);
      setWhy({ date: received.received_at, sender: received.sender_masked, subject: received.subject, attachment: received.attachment_name ?? "", checks: [!result.reasons.includes("sender_not_allowed"), !result.reasons.includes("not_signed"), !result.reasons.includes("not_pdf_or_image")] }); setDialog("why");
    } else if (received.outcome === "needs_password") setDialog("password");
    else if (received.outcome === "needs_owner") setDialog("owner");
    else if (received.document_id) await viewDocument(received.document_id);
  };
  const pendingConsent = consents.find(row => !row.accepted && (row.document_type === "vault_storing" || dialog === "forwarding-consent"));
  const uiInbox = inbox ? { ...inbox, last_received: inbox.items[0]?.received_at ?? null } : null;
  const subject = selected?.title ?? item?.attachment_name ?? "";
  const ownerId = selected?.id ?? item?.id ?? "";
  const request = requests[0];
  return <MutualFundsFrame tab="vault">
    {error && <div role="alert" className={styles.errorBan} style={{ position: "fixed", top: 16, right: 16, zIndex: 1000 }}>{copy.error}<button type="button" data-clickable="" data-effect="close" onClick={() => setError(false)}>{uploadCopy.close}</button></div>}
    {view === "created" && <ReportKindCards />}
    <VaultPage data={data} onUpload={beginUpload} onRetry={refresh} onGetStatements={() => setDialog("choice")}
      onRequest={() => void perform(() => requestPlan())} onWatchTutorial={() => setTutorial("cams")}
      onViewChange={next => navigate(next === "by-folio" ? paths.mutualFunds.vaultByFolio() : `${paths.mutualFunds.vault()}${next === "all" ? "" : `?view=${next}`}`)}
      onViewDocument={id => void perform(() => viewDocument(id))} onDownload={id => void perform(() => download(id))}
      onMove={id => { const doc = data.documents.find(row => row.id === id) ?? null; setSelected(doc); setItem(null); setDialog("owner"); }}
      onRequestFolio={id => void perform(async () => { const folio = data.folios.find(row => row.id === id); if (folio?.latest_document_id) await viewDocument(folio.latest_document_id); else await requestPlan(id); })}
      onForwarding={() => beginForwarding(Boolean(inbox?.accepting))} forwardingAccepting={inbox?.accepting ?? false} forwardingAddress={inbox?.address ?? null}
      onStorageReview={id => navigate(`${paths.mutualFunds.vault()}${id === "old_reports" || id === "old-reports" ? "?view=created" : id === "large_photos" || id === "photos" ? "?view=uploaded" : ""}`)} onWays={() => setDialog("ways")} onCasImport={() => { if (data.cas) void perform(() => heldImport(data.cas!.id)); }} onImport={toImport} onActivity={id => void perform(() => activityAction(id))}
      onRequestDetails={() => request ? setDialog("overdue") : void perform(() => requestPlan())}
      onDelete={ids => { setDeleting(ids); setDialog("delete"); }}
      renderReportActions={doc => <ReportRowMenu onError={() => setError(true)} documentId={doc.id} canCreateAgain={doc.report_kind !== "mira_receipt"} onView={() => void perform(() => viewDocument(doc.id))} onDownload={() => void perform(() => download(doc.id))} onRename={() => { setSelected(doc); setTitle(doc.title); setDialog("rename"); }} onDelete={() => { setDeleting([doc.id]); setDialog("delete"); }} onCreated={job => void report.start(job.kind ?? "journal", {}, job)} />}
    />
    <div ref={host}>

      {(dialog === "upload" || (dialog === "forwarding-consent" && pendingConsent?.document_type === "vault_storing")) && <UploadDrawer data={upload} members={scope.members} consentContent={consents.find(row => row.document_type === "vault_storing")?.content} onClose={close}
        onConsent={() => agree("vault_storing")} onRead={async (file, password) => uploadForScreen(await api.readVaultUpload(file, password), file)}
        onSave={async submissions => {
          const filed: string[] = [];
          for (const submission of submissions) {
            const doc = await api.uploadVaultDocument(submission); filed.push(doc.title);
          }
          setUpload(previous => ({ ...previous, filed }));
          const folios = await api.getVaultByFolio(scope.viewMode === "member" ? scope.memberId ?? undefined : undefined);
          setUpload(previous => ({ ...previous, gaps: folios.rows.filter(row => row.status === "missing").map(row => ({ folio_id: row.folio_id, label: `${row.scheme_name} ${row.folio_masked}` })) }));
        }} onRequestMissing={ids => void perform(() => requestPlan(ids[0]))} setPendingImportFile={setPendingImportFile} navigateToImport={toImport} />}
      {dialog === "forwarding-consent" && pendingConsent?.document_type === "vault_forwarding" && <div className={styles.drawerBackdrop}><div role="dialog" aria-modal="true" className={styles.drawer}><VaultConsentContent content={pendingConsent.content} /><div className={styles.dlgFooter}><button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={close}>{uploadCopy.cancel}</button><button type="button" data-clickable="" data-effect="open" className={styles.btn} disabled={busy} onClick={() => void agree("vault_forwarding")}>{uploadCopy.consentContinue}</button></div></div></div>}
      {dialog === "member" && <div className={styles.drawerBackdrop}><div role="dialog" aria-modal="true" aria-label={uploadCopy.requestTitle} className={styles.drawer}><h2>{uploadCopy.requestTitle}</h2><div className={styles.fieldLabel}>{uploadCopy.for}</div>{scope.members.map(member => <button key={member.id} type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={() => void perform(() => requestPlan(undefined, member.id))}>{member.name}</button>)}<button type="button" data-clickable="" data-effect="close" className={styles.btnSecondary} onClick={close}>{uploadCopy.close}</button></div></div>}
      {dialog === "choice" && <GetStatementsDialog onClose={close} data={{ forwarding_enabled: forwarding, folio: null }} onChoose={route => route === "R3" ? beginUpload() : route === "R2" ? beginForwarding() : void perform(() => requestPlan())} />}
      {dialog === "plan" && plan && <RequestPlanDrawer onWatchTutorial={() => setTutorial("cams")} onClose={close} data={plan} members={scope.members} onMemberChange={memberId => void perform(() => requestPlan(undefined, memberId))} copyText={text => navigator.clipboard.writeText(text)} openRegistrar={registrar => {
        const group = plan.groups.find(row => row.slug === registrar || row.registrar.toLowerCase() === registrar);
        if (group?.url) window.open(group.url, "_blank", "noopener,noreferrer");
      }} createRequest={async submission => { await api.createVaultRequest(submission); }} onMakeAutomatic={() => setDialog("automatic")} />}
      {dialog === "automatic" && <MakeAutomaticDialog forwarding_enabled={forwarding} onSetUp={() => beginForwarding()} onClose={() => { close(); refresh(); }} />}
      {dialog === "forwarding" && uiInbox && forwarding && <ForwardingSetupDrawer data={{ inbox: uiInbox, step: 1, provider: "gmail" }} open getInbox={async () => { try { return { ...await api.getVaultInbox(), last_received: null }; } catch { setError(true); return uiInbox; } }} onClose={() => { close(); refresh(); }} onGetStatements={() => setDialog("choice")} onWatchTutorial={() => setTutorial("gmail")} />}
      {dialog === "settings" && uiInbox && forwarding && <ForwardingSettingsDrawer data={uiInbox} onUpdate={async patch => { try { const next = await api.updateVaultInbox(patch); setInbox(next); return { ...next, last_received: next.items[0]?.received_at ?? null }; } catch { setError(true); return uiInbox; } }} onRotate={async () => { try { const next = await api.rotateVaultInbox(); setInbox(next); return { ...next, last_received: null }; } catch { setError(true); return uiInbox; } }} onClose={close} />}
      {dialog === "viewer" && viewer && <DocumentViewer data={viewer} open getFile={getFile} onClose={close} onDownload={id => void perform(() => download(id))} onMove={() => setDialog("owner")} onDelete={id => { setDeleting([id]); setDialog("delete"); }} />}
      {dialog === "delete" && <DeleteDialog data={{ documents: data.documents.filter(doc => deleting.includes(doc.id)).map(doc => ({ id: doc.id, label: doc.title, registrar: doc.issuer })) }} onDelete={ids => perform(async () => { await api.deleteVaultDocuments(ids); close(); refresh(); })} onClose={close} />}
      {dialog === "owner" && <WhoseIsThisDialog onError={() => setError(true)} onClose={close} data={{ moving: selected?.status === "filed", document_id: ownerId, filename: subject, folio_last4: selected?.folio_masked?.slice(-4) ?? "", members: scope.members, suggested_name: null, selected_member_id: selected?.member_id ?? null }}
        createMember={async member => { const created = await api.createVaultMember(member.name, member.relationship === "daughter" ? "child" : member.relationship); await scope.refreshMembers(); return created; }}
        assign={(id, member) => perform(async () => { if (item) await api.assignVaultInboxItem(id, member); else await api.assignVaultDocument(id, member); close(); refresh(); })} onDelete={id => perform(async () => { if (item) await api.dismissInboxItem(id); else await api.deleteVaultDocument(id); close(); refresh(); })} />}
      {dialog === "password" && <PasswordDialog data={{ generic: true, id: ownerId, member: selected?.member_label ?? "", registrar: selected?.issuer ?? item?.sender_domain ?? "", fund: subject, folio_last4: selected?.folio_masked?.slice(-4) ?? "", arrived_time: item?.received_at ?? selected?.added_on ?? "" }} onSkip={close} onUnlock={async (id, values) => { try { if (item) await api.unlockVaultInboxItem(id, values); else await api.unlockVaultDocument(id, values); close(); refresh(); } catch { setError(true); } }} />}
      {dialog === "why" && why && <RejectedWhyDialog data={why} onClose={close} />}
      {dialog === "ways" && <div className={styles.drawerBackdrop}><div role="dialog" aria-modal="true" aria-label={detailCopy.waysTitle} className={styles.drawer}><HowStatementsReachYou onClose={close} data={{ forwarding_enabled: forwarding, open_requests: requests.length, registrar: "CAMS" }} onRequest={() => void perform(() => requestPlan())} onManageForwarding={() => beginForwarding(Boolean(inbox?.accepting))} /></div></div>}
      {dialog === "overdue" && request && <div className={styles.drawerBackdrop}><div role="dialog" aria-modal="true" aria-label={detailCopy.checkTitle} className={styles.drawer}><button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={close}>{uploadCopy.close}</button><OverdueChecklist data={{ registrar: request.registrar === "cams" ? "CAMS" : "KFintech", closes_in_days: Math.max(0, Math.ceil((new Date(request.requested_at).getTime() + 72 * 3600000 - Date.now()) / 86400000)), ago: request.requested_at, folios: data.folios.filter(folio => request.folio_ids.includes(folio.id)).map(folio => `${folio.fund} ${folio.folio_masked}`).join(", "), forwarding_enabled: forwarding }} onCancel={() => void perform(async () => { await api.cancelVaultRequest(request.id); close(); refresh(); })} onUpload={beginUpload} onRequestAgain={() => void perform(() => requestPlan(request.folio_ids[0]))} /></div></div>}
      {dialog === "rename" && selected && <div className={styles.drawerBackdrop}><div role="dialog" aria-modal="true" className={styles.drawer}><h2>Rename</h2><button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={close}>{uploadCopy.cancel}</button><input className={styles.inp} aria-label="Rename" value={title} maxLength={120} onChange={event => setTitle(event.target.value)} /><button type="button" data-clickable="" data-effect="open" className={styles.btn} disabled={!title.trim()} onClick={() => void perform(async () => { await renameReport(selected.id, title.trim()); close(); refresh(); })}>Rename</button></div></div>}
    </div>
    {tutorial && <VaultTutorialDialog reducedMotion={reducedMotion} data={{ ...vaultTutorials[tutorial], forwarding_enabled: Boolean(inbox?.accepting) }} onClose={() => setTutorial(null)} />}
    {report.stage !== "choose" && <ReportProgress stage={report.stage} progress={report.progress} saved={report.saved} onCancel={() => void report.cancel()} onDownloadAgain={report.downloadAgain} onDone={() => { void report.cancel(); refresh(); }} onTryAgain={() => void report.cancel()} />}
  </MutualFundsFrame>;
}
