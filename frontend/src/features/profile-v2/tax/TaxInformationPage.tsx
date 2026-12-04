import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { TaxMemberRow } from "./TaxMemberRow";
import { fetchTaxProfiles, saveTaxProfile } from "./taxInfoApi";
import { TAX_INFO_COPY } from "./taxInfoCopy";
import type { TaxInfoMember, TaxInfoResponse, TaxProfileInput } from "./taxInfoTypes";
import "./taxInfo.css";

function isMemberDirty(draft: TaxInfoMember, saved: TaxInfoMember | undefined): boolean {
  if (!saved) return true;
  return (
    draft.regime !== saved.regime ||
    draft.slab_rate !== saved.slab_rate ||
    draft.income_band !== saved.income_band ||
    draft.residency !== saved.residency
  );
}

export function TaxInformationPage() {
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [choices, setChoices] = useState<TaxInfoResponse["choices"] | null>(null);
  const [savedMembers, setSavedMembers] = useState<TaxInfoMember[]>([]);
  const [draftMembers, setDraftMembers] = useState<TaxInfoMember[]>([]);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const requestRef = useRef(0);
  // Tax & Gains links to /profile/tax?member=<id> when that member's slab is missing:
  // bring that member's row into view and put focus in it once the page has loaded.
  const [searchParams] = useSearchParams();
  const requestedMemberId = searchParams.get("member");
  const sectionRef = useRef<HTMLElement>(null);
  const focusedRef = useRef(false);

  const load = useCallback(() => {
    const request = ++requestRef.current;
    setStatus("loading");
    setSaveError(null);
    fetchTaxProfiles()
      .then(data => {
        if (requestRef.current !== request) return;
        setChoices(data.choices);
        setSavedMembers(data.members);
        setDraftMembers(data.members);
        setStatus("ready");
      })
      .catch(() => {
        if (requestRef.current !== request) return;
        setStatus("error");
      });
  }, []);

  useEffect(() => {
    load();
    return () => {
      requestRef.current += 1;
    };
  }, [load]);

  useEffect(() => {
    if (status !== "ready" || !requestedMemberId || focusedRef.current) return;
    const rows = sectionRef.current?.querySelectorAll<HTMLElement>("[data-member-id]") ?? [];
    const row = Array.from(rows).find(el => el.dataset.memberId === requestedMemberId);
    if (!row) return;
    focusedRef.current = true;
    row.scrollIntoView?.({ block: "center" });
    row.querySelector<HTMLElement>("button, select, input")?.focus();
  }, [status, requestedMemberId]);

  const handleMemberChange = (memberId: string, next: TaxProfileInput) => {
    setSavedNotice(false);
    setSaveError(null);
    setDraftMembers(prev =>
      prev.map(member => (member.member_id === memberId ? { ...member, ...next } : member)),
    );
  };

  const handleSave = async () => {
    const savedById = new Map(savedMembers.map(member => [member.member_id, member]));
    const changed = draftMembers.filter(member =>
      isMemberDirty(member, savedById.get(member.member_id)),
    );
    setSaving(true);
    setSavedNotice(false);
    setSaveError(null);

    const updatedById = new Map(savedById);
    try {
      for (const member of changed) {
        const body: TaxProfileInput = {
          regime: member.regime,
          slab_rate: member.slab_rate,
          income_band: member.income_band,
          residency: member.residency,
        };
        const view = await saveTaxProfile(member.member_id, body);
        updatedById.set(member.member_id, {
          ...member,
          ...view,
        });
      }
      const nextSaved = draftMembers.map(
        member => updatedById.get(member.member_id) ?? member,
      );
      setSavedMembers(nextSaved);
      setDraftMembers(nextSaved);
      setSavedNotice(true);
    } catch {
      const nextSaved = savedMembers.map(
        member => updatedById.get(member.member_id) ?? member,
      );
      setSavedMembers(nextSaved);
      setSaveError(TAX_INFO_COPY.saveError);
    } finally {
      setSaving(false);
    }
  };

  const hasNri = draftMembers.some(member => member.residency === "nri");

  return (
    <section ref={sectionRef} data-testid="mf-ti-page" className="mf-ti-card shadow-sm">
      <h2 className="font-heading text-lg font-semibold text-[var(--ui-text)]">
        {TAX_INFO_COPY.title}
      </h2>
      <p className="mf-ti-intro text-sm">{TAX_INFO_COPY.intro}</p>
      <p className="mt-2 text-xs text-[var(--ui-text-muted)]">
        {TAX_INFO_COPY.explanation}
      </p>

      {status === "loading" ? (
        <div aria-busy="true" className="mt-4 space-y-2.5">
          <div className="h-20 animate-pulse rounded-xl bg-[var(--ui-card)]" />
          <div className="h-20 animate-pulse rounded-xl bg-[var(--ui-card)]" />
        </div>
      ) : null}

      {status === "error" ? (
        <div
          data-testid="mf-ti-error"
          role="alert"
          className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--neg)] bg-[var(--neg-bg)] px-4 py-3 text-sm text-[var(--neg-text)]"
        >
          <span>Couldn&apos;t load tax profiles. Try again.</span>
          <button
            type="button"
            data-clickable=""
            data-effect="retry"
            onClick={load}
            className="rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-elevated)] px-3 py-1.5 text-xs font-medium text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            Retry
          </button>
        </div>
      ) : null}

      {status === "ready" && choices ? (
        <>
          <div className="mf-ti-list">
            {draftMembers.map((member, index) => (
              <TaxMemberRow
                key={member.member_id}
                member={member}
                choices={choices}
                toneIndex={index}
                selected={member.member_id === requestedMemberId}
                onChange={next => handleMemberChange(member.member_id, next)}
              />
            ))}
          </div>

          {hasNri ? (
            <p
              role="status"
              className="mt-3 rounded-xl border border-[var(--warn)] bg-[var(--warn-bg)] px-3.5 py-2.5 text-xs font-medium text-[var(--warn-text)]"
            >
              {TAX_INFO_COPY.nriNote}
            </p>
          ) : null}

          <div className="mf-ti-footer">
            {saveError ? (
              <p
                data-testid="mf-ti-error"
                role="alert"
                className="text-xs font-medium text-[var(--neg-text)]"
              >
                {saveError}
              </p>
            ) : null}
            {savedNotice ? (
              <p
                role="status"
                className="text-xs font-medium text-[var(--pos-text)]"
              >
                {TAX_INFO_COPY.saved}
              </p>
            ) : null}
            <button
              type="button"
              data-testid="mf-ti-save"
              data-clickable=""
              data-effect="save"
              disabled={saving}
              onClick={() => {
                void handleSave();
              }}
              className="mf-ti-save-btn focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {TAX_INFO_COPY.save}
            </button>
          </div>
        </>
      ) : null}

      <p className="mt-4 border-t border-[var(--ui-divider)] pt-3 text-[11px] text-[var(--ui-text-muted)]">
        {TAX_INFO_COPY.standardLine}
      </p>
    </section>
  );
}

export default TaxInformationPage;
