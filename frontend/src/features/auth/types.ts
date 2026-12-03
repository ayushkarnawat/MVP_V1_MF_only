export type InvestorType = "self_directed" | "advisor_assisted" | "mixed" | "beginner";
export type PrimaryGoal =
  | "wealth_creation"
  | "retirement"
  | "childrens_education"
  | "buy_home"
  | "financial_freedom"
  | "tax_planning";
export type Relationship = "self" | "spouse" | "parent" | "child" | "sibling" | "other";

export interface OtpRequestResponse {
  message: string;
  otp: string | null;
}

export interface OtpVerifyResponse {
  session_token: string;
  user_id: string;
  onboarding_step: string | null;
  onboarding_completed: boolean;
}

export interface MeResponse {
  flags?: Record<string, boolean>;
  user_id: string;
  phone_number: string;
  email: string | null;
  onboarding_step: string | null;
  onboarding_completed: boolean;
  investor_type: InvestorType | null;
  primary_goals: PrimaryGoal[] | null;
  // The self member's name (null before the name step is submitted); lets a
  // resumed onboarding session pre-fill and skip the name step.
  self_name: string | null;
  // Legal document types whose accepted version is behind the current one (the
  // re-consent gate shows while non-empty).
  consent_outdated: string[];
  consent_outdated_reason?: "head_change" | string | null;
  head_member_id?: string | null;
  head_change_pending?: HeadChangeStatus | null;
  pending_deletion?: boolean;
  deletion_scheduled_at?: string | null;
  // ISO 8601 account creation time; "Member since" on Profile reads it (added to GET /auth/me by the Profile plan, task T1).
  created_at: string;
}

export type HeadChangeParty = "current" | "new";
export type HeadChangeStatusValue = "pending" | "ready" | "cancelled" | "expired";

export interface HeadChangeCode {
  party: HeadChangeParty;
  channel: ContactChangeChannel;
  verified: boolean;
  otp: string | null;
}

export interface HeadChangeStatus {
  request_id: string;
  status: HeadChangeStatusValue;
  expires_in_seconds: number;
  verified_count: number;
  ready: boolean;
  current_email_verified: boolean;
  current_phone_verified: boolean;
  new_email_verified: boolean;
  new_phone_verified: boolean;
}

export interface HeadChangeStartResponse {
  request: HeadChangeStatus;
  codes: HeadChangeCode[];
}

export interface HeadChangeResendResponse {
  request: HeadChangeStatus;
  code: HeadChangeCode;
}

export interface PendingHeadChangeResponse {
  request: HeadChangeStatus | null;
}

export interface HeadChangeCompleteResponse {
  status: "completed";
  logout_required: boolean;
  discarded_review?: boolean;
}

export interface HeadChangeUndoResponse {
  status: "undone";
}

export interface ContactChangeReverseResponse {
  status: "reversed";
}

export interface MemberEligibilityItem {
  member_id: string;
  reasons: string[];
  waiting_cams_request?: boolean;
}

export interface HeadChangeEligibilityResponse {
  members: MemberEligibilityItem[];
}

export interface HeadChangePreviewOldHead {
  member_id: string;
  name: string;
}

export interface HeadChangePreviewNewHead {
  member_id: string;
  name: string;
  email: string;
  phone_number: string;
}

export interface HeadChangePreviewMember {
  member_id: string;
  name: string;
  label_before: Relationship | null;
  label_before_other: string | null;
  label_after: Relationship | null;
  label_after_other: string | null;
  review_recommended: boolean;
  cleared: boolean;
}

export interface HeadChangePreviewResponse {
  request_id: string;
  old_head: HeadChangePreviewOldHead;
  new_head: HeadChangePreviewNewHead;
  old_head_new_label: Relationship | null;
  members: HeadChangePreviewMember[];
  everyone_signed_out: boolean;
}

export interface HeadChangeErrorDetail {
  code: string | null;
  message: string;
}

export type AccountDeletionReason =
  | "not_using_enough"
  | "missing_feature"
  | "found_alternative"
  | "data_or_trust_concern"
  | "other";

export type ContactChangeChannel = "email" | "phone";

export interface UpdateMeBody {
  onboarding_step?: string;
  investor_type?: InvestorType;
  primary_goals?: PrimaryGoal[];
  onboarding_completed?: boolean;
}

export type ProfileField = "pan" | "relationship" | "phone_number" | "email";

export interface HouseholdMember {
  created_at?: string | null;
  has_statements?: boolean;
  id: string;
  name: string;
  // null until chosen in the Complete profile popup (optional).
  relationship: Relationship | null;
  relationship_other_label: string | null;
  origin: string;
  // First two + last two characters of the PAN, never the raw value.
  pan_masked: string | null;
  phone_number: string | null;
  email: string | null;
  name_from_statement: boolean;
  // Set when this member's PAN is held by another Unifolio account.
  pan_conflict: "other_account" | null;
  // The popup's PAN box is a typed field (member has no PAN of any kind).
  pan_editable: boolean;
  profile_completion: number;
  missing_fields: ProfileField[];
  // Deleting this member's last import also removes them.
  removed_with_last_import: boolean;
}

export interface MemberProfileBody {
  name?: string;
  relationship?: Exclude<Relationship, "self"> | null;
  relationship_other_label?: string | null;
  phone_number?: string;
  email?: string;
  pan?: string;
}

export interface MergeMemberResult {
  folios_moved: number;
  transactions_dropped: number;
}

export type ExistingMethod = "phone" | "email" | "google";

export interface LinkRequiredDetail {
  token: string;
  matched_email: string;
  existing_method: ExistingMethod;
}

export interface LinkRequiredResponse {
  link_required: LinkRequiredDetail;
}

export interface PhoneRequiredDetail {
  token: string;
  prefill_email: string | null;
}

export interface PhoneRequiredResponse {
  phone_required: PhoneRequiredDetail;
}

export interface EmailRequiredDetail {
  token: string;
  prefill_phone: string | null;
}

export interface EmailRequiredResponse {
  email_required: EmailRequiredDetail;
}

export interface EmailOtpRequiredDetail {
  token: string;
  prefill_email: string;
  otp: string | null; // only populated in dev-stub delivery mode
}

export interface EmailOtpRequiredResponse {
  email_otp_required: EmailOtpRequiredDetail;
}

export type OtpVerifyResult = OtpVerifyResponse | LinkRequiredResponse | PhoneRequiredResponse | EmailRequiredResponse;

export type EmailOtpVerifyResult = OtpVerifyResponse | PhoneRequiredResponse;

export function isLinkRequired(result: OtpVerifyResult): result is LinkRequiredResponse {
  return "link_required" in result;
}

export function isPhoneRequired(result: OtpVerifyResult): result is PhoneRequiredResponse {
  return "phone_required" in result;
}

export function isEmailRequired(result: OtpVerifyResult): result is EmailRequiredResponse {
  return "email_required" in result;
}
