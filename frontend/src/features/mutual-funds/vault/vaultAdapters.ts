import { formatDate } from "../../../lib/format";
import type { UploadReadingOut, VaultDocumentOut, VaultRequestPlanOut, VaultStorageOut } from "./vaultApiTypes";
import type { VaultDocument, VaultKind, VaultRequestPlan, VaultStorage, VaultUploadFile } from "./vaultTypes";
import { vaultCopy } from "./vaultCopy";

export function documentForScreen(doc: VaultDocumentOut, members: { id: string; name: string }[]): VaultDocument {
  return { ...doc, added_on: formatDate(doc.added_on), kind: doc.kind as VaultKind, report_kind: doc.report_kind as VaultDocument["report_kind"],
    status: doc.status as VaultDocument["status"], member_label: members.find(m => m.id === doc.member_id)?.name ?? (doc.member_id ? "" : vaultCopy.family),
    issuer: doc.issuer ?? "", period_label: doc.period_label ?? "",
    how_it_came: ({ forward: "Forwarded", upload: "Upload", request: "Request", created: "Created" } as const)[doc.how_it_came as "forward" | "upload" | "request" | "created"],
  };
}
export function uploadForScreen(reading: UploadReadingOut, file: File): VaultUploadFile {
  return { id: crypto.randomUUID(), name: file.name, result: reading.doc_class === "cas" ? "cas" : reading.locked ? "locked" : reading.doc_class === "unreadable" ? "unreadable" : "read",
    kind: (["soa", "gains", "confirmation"].includes(reading.doc_class) ? reading.doc_class : "other") as VaultKind,
    member_id: reading.member_id, folio_id: reading.folio_id, fund: reading.scheme_name ?? "", period: reading.period_label ?? "", issuer: reading.issuer ?? "" };
}
export function planForScreen(plan: VaultRequestPlanOut, member: string, forwarding: boolean): VaultRequestPlan {
  return { member_id: plan.member_id, member_name: member, period_from: null, period_to: null, forwarding_enabled: forwarding, error: null,
    groups: plan.groups.map(group => ({ registrar: group.label, slug: group.registrar, url: group.url, limitation: group.limitation,
      folios: group.folios.map(folio => ({ id: folio.folio_id, number: folio.folio_number, label: `${folio.scheme_name} ${folio.folio_masked}`, selected: folio.preselected })) })) };
}
const mb = (bytes: number) => Math.round(bytes / (1024 * 1024));
export function storageForScreen(storage: VaultStorageOut): VaultStorage {
  return { used_bytes: storage.used_bytes, limit_bytes: storage.limit_bytes, pct: Number(storage.pct),
    label: `${mb(storage.used_bytes)} MB of ${mb(storage.limit_bytes)} MB`,
    buckets: (["statements", "uploads", "reports"] as const).map((id, index) => ({ id, ...storage[id], label: `${["Statements", "Your uploads", "Reports"][index]} ${mb(storage[id].bytes)} MB · ${storage[id].files} files` })),
    free_tiles: (["large_photos", "old_reports", "sold_funds"] as const).flatMap((id, index) => storage[id].files ? [{ id,
      title: ["Large photos", "Reports you can create again", "Statements for sold funds"][index],
      detail: `${storage[id].files} ${["uploads over 5 MB", "reports older than a year", "files"][index]} · ${mb(storage[id].bytes)} MB` }] : []),
  };
}
