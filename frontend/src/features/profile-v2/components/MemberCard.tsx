import { AlertTriangle, Link2, Pencil, Trash2, Upload, UserMinus } from "lucide-react";
import { LastStatementCell } from "@/components/freshness/LastStatementCell";
import { addMemberCopy } from "@/components/members/addMemberCopy";
import type { HouseholdMember } from "@/features/auth/types";
import { ProfileNudge } from "@/features/dashboard/members/ProfileNudge";
import type { FreshnessRow } from "@/lib/freshness/types";
import { accessLevel } from "../lib/accessLevel";
import { addedLabel } from "../lib/addedLabel";
import { cleanName, firstName, relationshipText } from "../lib/memberLabels";
import { InitialsAvatar } from "./InitialsAvatar";
import { PanField } from "./PanField";

export interface MemberCardProps {
  member: HouseholdMember;
  tone: number;
  accountPhone?: string;
  accountEmail?: string | null;
  highlighted?: boolean;
  flagOn?: boolean;
  deleteFundsDisabled: boolean;
  freshnessRow?: FreshnessRow;
  onUpdateFreshness?: (memberId: string) => void;
  onEdit: () => void;
  onChangeInAccountInfo: () => void;
  onDeleteMember: () => void;
  onDeleteFunds: () => void;
  onAddStatement?: (memberId: string) => void;
  onFetchMfCentral?: (memberId: string) => void;
}

export function MemberCard({
  member,
  tone,
  accountPhone,
  accountEmail,
  highlighted = false,
  flagOn = false,
  deleteFundsDisabled,
  freshnessRow,
  onUpdateFreshness,
  onEdit,
  onChangeInAccountInfo,
  onDeleteMember,
  onDeleteFunds,
  onAddStatement,
  onFetchMfCentral,
}: MemberCardProps) {
  const isSelf = member.relationship === "self";
  const name = cleanName(member.name);
  const label = accessLevel(member.relationship);
  const phone = (isSelf ? accountPhone : member.phone_number) || "Not added";
  const email = (isSelf ? accountEmail : member.email) || "Not added";
  const heldElsewhere = Boolean(member.pan_masked) && member.pan_conflict === "other_account";
  const relationship = relationshipText(member);
  const noStatements = member.has_statements === false;
  const addedText = noStatements ? addedLabel(member.created_at ?? null, new Date()) : null;
  const memberFirstName = firstName(name) || name;

  return (
    <article
      aria-label={name || "Family member"}
      data-testid="member-card"
      data-member-id={member.id}
      data-highlighted={highlighted ? "true" : "false"}
      className={`rounded-xl border border-[var(--ui-divider)] p-4 ${
        noStatements ? "bg-[var(--warn-bg)]" : "bg-[var(--ui-card)]"
      } ${
        highlighted ? "ring-2 ring-[var(--ui-focus)]" : ""
      }`}
    >
      <div className="flex items-center gap-3">
        <InitialsAvatar name={member.name} size={40} tone={tone} />
        <div className="min-w-0 flex-1">
          {name ? (
            <p
              data-testid="member-name"
              title={name}
              className="truncate font-heading text-[13px] font-bold leading-[1.45] text-[var(--ui-text)]"
            >
              {name}
            </p>
          ) : (
            <p
              data-testid="member-name"
              className="truncate font-heading text-[13px] font-bold leading-[1.45] text-[var(--ui-text-muted)]"
            >
              Not added
            </p>
          )}
          {member.name_from_statement ? (
            <p data-testid="name-caption" className="text-xs text-[var(--ui-text-muted)]">
              from your statement
            </p>
          ) : null}
        </div>
        <span
          data-testid="access-pill"
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
            label === "Admin"
              ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
              : "border border-[var(--ui-divider)] bg-[var(--ui-elevated)] text-[var(--ui-text-muted)]"
          }`}
        >
          {label}
        </span>
      </div>

      {noStatements ? (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span
            data-testid="mf-am-chip"
            className="inline-flex items-center gap-1 rounded-full border border-[var(--warn)] bg-[var(--warn-bg)] px-2.5 py-0.5 text-xs font-semibold text-[var(--warn-text)]"
          >
            <AlertTriangle size={12} aria-hidden="true" />
            <span>{addMemberCopy.noStatements}</span>
          </span>
          {addedText ? (
            <span data-testid="mf-am-added-label" className="text-[11.5px] text-[var(--ui-text-muted)]">
              {addedText}
            </span>
          ) : null}
        </div>
      ) : null}

      <dl className="mt-4 grid gap-4 sm:grid-cols-2">
        <div data-testid="field-pan" className="min-w-0">
          <dt className="text-xs font-medium text-[var(--ui-text-muted)]">PAN</dt>
          <dd className="mt-1 min-w-0">
            <PanField panMasked={member.pan_masked} conflict={heldElsewhere} />
            {heldElsewhere ? (
              <p data-testid="pan-conflict-caption" aria-hidden="true" className="mt-1 text-xs text-[var(--ui-text-muted)]">
                On another Unifolio account
              </p>
            ) : null}
          </dd>
        </div>

        <div data-testid="field-relationship" className="min-w-0">
          <dt className="text-xs font-medium text-[var(--ui-text-muted)]">Relationship</dt>
          <dd className="mt-1 min-w-0">
            <span
              className={`block truncate text-sm ${
                relationship === "Not set"
                  ? "font-normal text-[var(--ui-text-muted)]"
                  : "font-semibold text-[var(--ui-text)]"
              }`}
            >
              {relationship}
            </span>
          </dd>
        </div>

        <div data-testid="field-phone" className="min-w-0">
          <dt className="text-xs font-medium text-[var(--ui-text-muted)]">Phone</dt>
          <dd className="mt-1 min-w-0">
            <span
              className={`block truncate text-sm ${
                phone === "Not added"
                  ? "font-normal text-[var(--ui-text-muted)]"
                  : "font-semibold text-[var(--ui-text)]"
              }`}
            >
              {phone}
            </span>
          </dd>
        </div>

        <div data-testid="field-email" className="min-w-0">
          <dt className="text-xs font-medium text-[var(--ui-text-muted)]">Email</dt>
          <dd className="mt-1 min-w-0">
            <span
              className={`block truncate text-sm ${
                email === "Not added"
                  ? "font-normal text-[var(--ui-text-muted)]"
                  : "font-semibold text-[var(--ui-text)]"
              }`}
            >
              {email}
            </span>
          </dd>
        </div>

        {freshnessRow && (
          <div data-testid="field-last-statement" className="min-w-0 sm:col-span-2">
            <dt className="text-xs font-medium text-[var(--ui-text-muted)]">Last statement</dt>
            <dd className="mt-1 min-w-0">
              <LastStatementCell row={freshnessRow} onUpdate={id => onUpdateFreshness?.(id)} />
            </dd>
          </div>
        )}
      </dl>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        {isSelf ? (
          <button
            type="button"
            onClick={onChangeInAccountInfo}
            className="text-xs font-semibold text-[var(--pos-text)] hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            Change in Account Info
          </button>
        ) : null}
        {member.profile_completion < 100 ? (
          <ProfileNudge member={member} onOpen={onEdit} variant="compact" />
        ) : (
          <button
            type="button"
            onClick={onEdit}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-card)] px-3 py-1.5 text-xs font-medium text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            <Pencil size={13} aria-hidden="true" />
            <span>Edit profile</span>
          </button>
        )}
        <span className="ml-auto flex flex-wrap items-center gap-2">
          {noStatements && flagOn ? (
            <button
              type="button"
              data-testid="mf-am-row-mfc"
              data-clickable=""
              data-effect="open"
              onClick={() => onFetchMfCentral?.(member.id)}
              className="inline-flex h-8 items-center gap-1.5 rounded-[9px] border border-[var(--info-border)] bg-[var(--ui-elevated)] px-3 text-[13px] font-semibold text-[var(--info-text)] hover:bg-[var(--info-bg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
            >
              <Link2 size={14} aria-hidden="true" />
              <span>{addMemberCopy.mfCentralChip}</span>
            </button>
          ) : null}
          {noStatements ? (
            <button
              type="button"
              data-testid="mf-am-row-add"
              data-clickable=""
              data-effect="navigate"
              onClick={() => onAddStatement?.(member.id)}
              className="inline-flex h-8 items-center gap-1.5 rounded-[9px] border border-[var(--shell-accent)] bg-[var(--shell-accent)] px-3 text-[13px] font-semibold text-[var(--ui-tooltip-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
            >
              <Upload size={14} aria-hidden="true" />
              <span>{addMemberCopy.addStatement(memberFirstName)}</span>
            </button>
          ) : null}
          {!isSelf ? (
            <button
              type="button"
              aria-label={`Delete ${name || "this member"} from your family`}
              onClick={onDeleteMember}
              className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-semibold text-[var(--neg-text)] hover:bg-[var(--neg-bg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              <UserMinus size={15} aria-hidden="true" />
              <span>Delete member</span>
            </button>
          ) : null}
          <button
            type="button"
            aria-label={`Delete all funds for ${name || "this member"}`}
            disabled={deleteFundsDisabled}
            onClick={onDeleteFunds}
            className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-semibold text-[var(--neg-text)] hover:bg-[var(--neg-bg)] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            <Trash2 size={15} aria-hidden="true" />
            <span>Delete all funds</span>
          </button>
        </span>
      </div>
    </article>
  );
}
