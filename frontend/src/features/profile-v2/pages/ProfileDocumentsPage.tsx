import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowUpRight, TriangleAlert } from "lucide-react";
import { getToken } from "@/features/auth/session";
import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "@/lib/apiClient";
import { formatDate } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { useAppNavigate } from "@/shell/nav/useAppNavigate";
import { ProfileFrame } from "../ProfileFrame";

interface ProfileVaultDoc {
  id: string;
  kind: string;
  report_kind: string | null;
  title: string;
  folio_masked: string | null;
  member_id: string | null;
  issuer: string | null;
  period_label: string | null;
  how_it_came: string;
  added_on: string;
  status: string;
}

interface ProfileVaultConsent {
  document_type: string;
  accepted: boolean;
}

type DocCategory = "all" | "statements" | "soas" | "tax" | "other";

type PageState =
  | { status: "loading" }
  | { status: "error" }
  | { status: "no_consent" }
  | { status: "ready"; docs: ProfileVaultDoc[] };

function categoryOf(doc: ProfileVaultDoc): Exclude<DocCategory, "all"> {
  if (doc.kind === "soa") return "soas";
  if (doc.kind === "gains" || (doc.kind === "report" && doc.report_kind === "tax")) return "tax";
  if (doc.kind === "confirmation" || doc.kind === "cas") return "statements";
  return "other";
}

function categoryLabel(cat: Exclude<DocCategory, "all">): string {
  switch (cat) {
    case "statements":
      return "Statements";
    case "soas":
      return "SOAs";
    case "tax":
      return "Tax";
    case "other":
      return "Other";
  }
}

async function vaultGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const token = getToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await cachedFetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    signal,
    headers,
  });
  if (!res.ok) throw new ApiError(res.status, await parseErrorDetail(res));
  return (await res.json()) as T;
}

async function fetchDocumentBlob(id: string, download: boolean): Promise<Blob> {
  const token = getToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await cachedFetch(
    `${API_BASE_URL}/vault/documents/${encodeURIComponent(id)}/file?download=${download ? "1" : "0"}`,
    { cache: "no-store", headers },
  );
  if (!res.ok) throw new ApiError(res.status, await parseErrorDetail(res));
  return res.blob();
}

export default function ProfileDocumentsPage() {
  const navigate = useAppNavigate();
  const [state, setState] = useState<PageState>({ status: "loading" });
  const [filter, setFilter] = useState<DocCategory>("all");
  const requestRef = useRef(0);

  const load = useCallback(() => {
    const req = ++requestRef.current;
    const controller = new AbortController();
    setState({ status: "loading" });

    Promise.all([
      vaultGet<ProfileVaultConsent[]>("/vault/consents?document_type=vault_storing", controller.signal),
      vaultGet<ProfileVaultDoc[]>("/vault/documents", controller.signal),
    ])
      .then(([consents, docs]) => {
        if (requestRef.current !== req || controller.signal.aborted) return;
        const accepted = consents.some(c => c.document_type === "vault_storing" && c.accepted);
        if (!accepted) {
          setState({ status: "no_consent" });
          return;
        }
        setState({ status: "ready", docs });
      })
      .catch(() => {
        if (requestRef.current !== req || controller.signal.aborted) return;
        setState({ status: "error" });
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    const abort = load();
    return () => {
      requestRef.current += 1;
      abort();
    };
  }, [load]);

  const counts = useMemo(() => {
    if (state.status !== "ready") {
      return { all: 0, statements: 0, soas: 0, tax: 0, other: 0 };
    }
    const tally = { all: state.docs.length, statements: 0, soas: 0, tax: 0, other: 0 };
    for (const doc of state.docs) {
      tally[categoryOf(doc)] += 1;
    }
    return tally;
  }, [state]);

  const visibleDocs = useMemo(() => {
    if (state.status !== "ready") return [];
    if (filter === "all") return state.docs;
    return state.docs.filter(doc => categoryOf(doc) === filter);
  }, [state, filter]);

  const openVault = () => {
    void navigate(paths.mutualFunds.vault());
  };

  const handleFileAction = async (doc: ProfileVaultDoc, download: boolean) => {
    const blob = await fetchDocumentBlob(doc.id, download);
    const url = URL.createObjectURL(blob);
    if (download) {
      const anchor = document.createElement("a");
      anchor.href = url;
      const ext = blob.type === "image/png" ? ".png" : blob.type === "image/jpeg" ? ".jpg" : ".pdf";
      anchor.download = /\.(pdf|png|jpe?g)$/i.test(doc.title) ? doc.title : `${doc.title}${ext}`;
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } else {
      window.open(url, "_blank", "noopener,noreferrer");
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    }
  };

  const chips: { key: DocCategory; label: string }[] = [
    { key: "all", label: `All ${counts.all}` },
    { key: "statements", label: `Statements ${counts.statements}` },
    { key: "soas", label: `SOAs ${counts.soas}` },
    { key: "tax", label: `Tax ${counts.tax}` },
    { key: "other", label: `Other ${counts.other}` },
  ];

  return (
    <ProfileFrame>
      <section
        data-testid="qf-profile-docs-page"
        className="rounded-[14px] border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5 shadow-sm"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-heading text-lg font-semibold text-[var(--ui-text)]">
              Your documents
            </h2>
            <p className="mt-1 text-sm text-[var(--ui-text-muted)]">
              A simple view. To request statements or upload, use the Vault.
            </p>
          </div>
          <button
            type="button"
            data-testid="qf-profile-docs-open-vault"
            onClick={openVault}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-card)] px-3.5 py-2 text-xs font-semibold text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            <span>Open Vault</span>
            <ArrowUpRight size={14} aria-hidden="true" />
          </button>
        </div>

        {state.status === "loading" && (
          <div role="status" data-testid="qf-profile-docs-loading" className="mt-5 space-y-3">
            <div className="h-12 animate-pulse rounded-xl bg-[var(--ui-card)]" />
            <div className="h-12 animate-pulse rounded-xl bg-[var(--ui-card)]" />
          </div>
        )}

        {state.status === "error" && (
          <div
            role="alert"
            data-testid="qf-profile-docs-error"
            className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--warn)] bg-[var(--warn-bg)] px-4 py-3 text-sm text-[var(--warn-text)]"
          >
            <div className="flex items-center gap-2">
              <TriangleAlert size={16} aria-hidden="true" />
              <span>Could not load your documents.</span>
            </div>
            <button
              type="button"
              onClick={() => load()}
              className="rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-card)] px-3 py-1.5 text-xs font-medium text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              Retry
            </button>
          </div>
        )}

        {(state.status === "no_consent" || (state.status === "ready" && state.docs.length === 0)) && (
          <div
            data-testid="qf-profile-docs-empty"
            className="mt-5 rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-card)] px-4 py-6 text-center"
          >
            <p className="text-sm text-[var(--ui-text-muted)]">
              Documents live in your Vault. Open Vault to get started.
            </p>
          </div>
        )}

        {state.status === "ready" && state.docs.length > 0 && (
          <div className="mt-4">
            <div className="mb-3 flex flex-wrap gap-2" role="group" aria-label="Document categories">
              {chips.map(chip => {
                const active = filter === chip.key;
                return (
                  <button
                    key={chip.key}
                    type="button"
                    data-testid={`qf-profile-docs-chip-${chip.key}`}
                    aria-pressed={active}
                    onClick={() => setFilter(chip.key)}
                    className={
                      active
                        ? "rounded-full bg-[var(--pos-bg)] px-3 py-1 text-xs font-semibold text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                        : "rounded-full bg-[var(--ui-card)] px-3 py-1 text-xs font-medium text-[var(--ui-text-muted)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                    }
                  >
                    {chip.label}
                  </button>
                );
              })}
            </div>

            <ul className="divide-y divide-[var(--ui-divider)]">
              {visibleDocs.map(doc => {
                const cat = categoryOf(doc);
                const dateLabel = formatDate(doc.added_on);
                const meta = [categoryLabel(cat), dateLabel !== "—" ? dateLabel : doc.period_label]
                  .filter(Boolean)
                  .join(" · ");
                return (
                  <li
                    key={doc.id}
                    data-testid="qf-profile-docs-row"
                    className="flex flex-wrap items-center justify-between gap-3 py-3"
                  >
                    <div>
                      <div className="text-sm font-medium text-[var(--ui-text)]">{doc.title}</div>
                      <div className="text-xs text-[var(--ui-text-muted)]">{meta}</div>
                    </div>
                    <div className="flex items-center gap-2 text-xs font-medium text-[var(--ui-text)]">
                      <button
                        type="button"
                        onClick={() => void handleFileAction(doc, false)}
                        className="underline hover:opacity-80 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                      >
                        View
                      </button>
                      <span aria-hidden="true" className="text-[var(--ui-text-muted)]">·</span>
                      <button
                        type="button"
                        onClick={() => void handleFileAction(doc, true)}
                        className="underline hover:opacity-80 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                      >
                        Download
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
      </section>
    </ProfileFrame>
  );
}
