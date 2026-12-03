import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import AuthIdentityProvider, InvestorType, PrimaryGoal
from app.services.legal.consent import AcceptedDocument

PROVIDER_TO_METHOD_LABEL: dict[AuthIdentityProvider, str] = {
    AuthIdentityProvider.PHONE_OTP: "phone",
    AuthIdentityProvider.EMAIL_OTP: "email",
    AuthIdentityProvider.GOOGLE: "google",
    AuthIdentityProvider.EMAIL_PASSWORD: "email",  # benched — kept, unused going forward
}


def normalize_email(value: object) -> object:
    """Canonicalizes an email identifier to strip+lowercase form.

    Email is an identity key here (`otp_requests.email`,
    `auth_identities.provider_subject`/`email`, and the Design Spec §4
    collision lookup), and all of those compare as plain strings — so
    `Victim@Example.com` and `victim@example.com` would otherwise be two
    distinct identities and the collision/linking system would never fire.
    Normalizing at the request boundary means every downstream comparison
    already operates on one canonical form. Non-string input (including
    `None`) is passed through untouched so Pydantic's own type errors, and
    the exactly-one-identifier check, still behave as before.
    """
    if isinstance(value, str):
        return value.strip().lower()
    return value


_INDIAN_MOBILE = re.compile(r"(?:\+91|0091|91|0)?([6-9][0-9]{9})")
# The whitespace of JavaScript's `\s`, exactly (not Python's, which also counts \x1c to \x1f and \x85 and omits \ufeff), so a number the
# browser folds is folded here and a number the browser rejects is not (independent Codex review of B-2, finding 8).
_JS_WHITESPACE = "\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
_PHONE_NOISE = re.compile("[" + _JS_WHITESPACE + r"()\-]")


def strip_phone_noise(value: str) -> str:
    """Removes spaces (the browser's set), dashes and brackets from a phone number as typed."""
    return _PHONE_NOISE.sub("", value)

# One mailbox: no whitespace, comma, semicolon, angle bracket, bracket, backslash, quote or second `@`.
_MAILBOX = re.compile(r"[^\s,;<>()\[\]\\\":@]+@[^\s,;<>()\[\]\\\":@]+")


def single_mailbox(value: object) -> object:
    """Rejects anything that is not exactly one mailbox. The shared SES sender splits its address on commas (that is how the ops
    alert list works), so `a@example.com,b@example.org` used to count as ONE recipient for the address guard and the 60-second rule
    and still reach two inboxes (independent Codex review of B-2, finding 2). Non-text input passes through for Pydantic's own error."""
    if isinstance(value, str) and not _MAILBOX.fullmatch(value):
        raise ValueError("Enter one email address.")
    return value


def normalize_phone(value: object) -> object:
    """Canonicalizes an Indian mobile number to `+91XXXXXXXXXX`.

    Same reason as `normalize_email`: the phone number is an identity key (`users.phone_number`, the `phone_otp` identity's
    subject, `otp_requests.phone_number`, the 60-second resend rule and the per-address guard) and all of them compare plain
    strings, so `9000000001`, `09000000001` and `+91 90000 00001` would otherwise be three different people. The browser already
    sends `+91XXXXXXXXXX` (`validateIndianPhone`); this makes every other caller land on the same form.

    Anything that is not an Indian mobile in one of the browser's accepted spellings (spaces, dashes, brackets, then `+91`,
    `0091`, `91` or a leading `0`) is returned exactly as sent, so no existing answer changes for it. Because the prefix
    alternatives are tried in order and the number part is exactly ten digits, `9123456789` stays a ten-digit number.
    """
    if not isinstance(value, str):
        return value
    match = _INDIAN_MOBILE.fullmatch(strip_phone_noise(value))
    return f"+91{match[1]}" if match else value


class OtpRequestBody(BaseModel):
    phone_number: str
    pending_token: str | None = None
    # Staging-QA fix 1 (2026-09-30): with no pending_token, "signup" rejects a
    # registered number and "login" an unknown one BEFORE a code is sent.
    # Omitted = legacy behaviour (internal test callers).
    flow: Literal["signup", "login"] | None = None
    # 2026-10-07: a phone sign-up's T&C + Privacy agreement, made by clicking
    # "Get OTP". Captured on the OTP row (0030); ignored for login / pending_token.
    accepted_documents: list[AcceptedDocument] | None = None

    @field_validator("phone_number", mode="before")
    @classmethod
    def _normalize_phone(cls, value: object) -> object:
        return normalize_phone(value)


class OtpRequestResponse(BaseModel):
    message: str
    otp: str | None = None  # only populated in dev-stub delivery mode


class OtpVerifyBody(BaseModel):
    phone_number: str
    otp: str
    pending_token: str | None = None
    # auth-flow-redesign FR-3/FR-8a (2026-09-28): disambiguates "signup" vs
    # "login" ONLY when pending_token is absent (when present, the existing
    # pending-token branch logic already knows what it's doing regardless
    # of flow). Omitted entirely preserves the exact legacy behavior every
    # existing test/internal caller relies on — see otp/verify's own
    # docstring in api/auth.py for which branch that is.
    flow: Literal["signup", "login"] | None = None
    # Consent core (Task 8): T&C + Privacy agreed on the sign-up screen.
    # Required (current versions) only for flow="signup"; ignored otherwise.
    accepted_documents: list[AcceptedDocument] | None = None

    @field_validator("phone_number", mode="before")
    @classmethod
    def _normalize_phone(cls, value: object) -> object:
        return normalize_phone(value)


class SignupEmailBody(BaseModel):
    email: str
    # Consent core (Task 8): required -- this is a sign-up's first step.
    accepted_documents: list[AcceptedDocument] | None = None

    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value: object) -> object:
        return single_mailbox(normalize_email(value))


class OtpVerifyResponse(BaseModel):
    session_token: str
    user_id: str
    onboarding_step: str | None
    onboarding_completed: bool


class LinkRequiredDetail(BaseModel):
    token: str
    matched_email: str
    existing_method: str  # "phone" | "email" | "google"


class LinkRequiredResponse(BaseModel):
    link_required: LinkRequiredDetail


class PhoneRequiredDetail(BaseModel):
    token: str
    prefill_email: str | None


class PhoneRequiredResponse(BaseModel):
    phone_required: PhoneRequiredDetail


class EmailRequiredDetail(BaseModel):
    token: str
    prefill_phone: str | None


class EmailRequiredResponse(BaseModel):
    email_required: EmailRequiredDetail


class EmailOtpRequiredDetail(BaseModel):
    token: str
    prefill_email: str
    otp: str | None = None  # only populated in dev-stub delivery mode


class EmailOtpRequiredResponse(BaseModel):
    email_otp_required: EmailOtpRequiredDetail


class EmailOtpRequestBody(BaseModel):
    email: str
    # auth-flow-redesign FR-4 (2026-09-28): set only when this is the email
    # step of a phone-first signup, attaching the email to the
    # already-phone-verified pending record before the OTP is sent.
    pending_token: str | None = None
    # Staging-QA fix 1: only "login" exists here -- email sign-up starts at
    # /auth/signup/email, and the phone-first email step carries pending_token.
    flow: Literal["login"] | None = None

    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value: object) -> object:
        return single_mailbox(normalize_email(value))


class EmailOtpVerifyBody(BaseModel):
    email: str
    otp: str
    # Optional now (remove-password-auth handoff spec §5): a fresh-signup or
    # step-up-link caller supplies this; a plain-login caller (no pending
    # record involved at all) does not.
    pending_token: str | None = None

    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value: object) -> object:
        return single_mailbox(normalize_email(value))


class GoogleAuthBody(BaseModel):
    id_token: str
    pending_token: str | None = None
    # Consent core (Task 8): required only when this Google identity turns
    # out to be a brand-new account (phone_required); logins/links ignore it.
    accepted_documents: list[AcceptedDocument] | None = None


class SessionRefreshResponse(BaseModel):
    expires_at: str


MAX_GOALS = 6


class UpdateMeBody(BaseModel):
    onboarding_step: str | None = None
    investor_type: InvestorType | None = None
    primary_goals: list[PrimaryGoal] | None = None
    onboarding_completed: bool | None = None

    @field_validator("primary_goals")
    @classmethod
    def _dedupe_goals(cls, value: list[PrimaryGoal] | None) -> list[PrimaryGoal] | None:
        if value is None:
            return None
        unique = list(dict.fromkeys(value))
        if not 1 <= len(unique) <= MAX_GOALS:
            raise ValueError("Pick between 1 and 6 goals.")
        return unique


class MeResponse(BaseModel):
    flags: dict[str, bool] = Field(default_factory=dict)
    user_id: str
    phone_number: str
    email: str | None
    onboarding_step: str | None
    onboarding_completed: bool
    investor_type: InvestorType | None
    primary_goals: list[PrimaryGoal] | None
    pending_deletion: bool
    deletion_scheduled_at: datetime | None
    self_name: str | None = None
    # "head_change" while the sign-up documents were withdrawn by a Head of Family swap or undo
    # and are not agreed to again yet; the re-consent screen uses it for its own wording.
    consent_outdated_reason: str | None = None
    head_member_id: str | None = None
    # Quoted: the model is defined further down this file.
    head_change_pending: "HeadChangeStatusResponse | None" = None
    # Account creation time, for the Profile "Member since" line.
    created_at: datetime
    # Sign-up documents (T&C / Privacy) without a current GIVEN row --
    # non-empty means the client must ask the user to agree again.
    consent_outdated: list[str] = []


DeletionReason = Literal[
    "not_using_enough",
    "missing_feature",
    "found_alternative",
    "data_or_trust_concern",
    "other",
]


class ReactivateBody(BaseModel):
    accepted_documents: list[AcceptedDocument]


class AccountDeletionBody(BaseModel):
    reason: DeletionReason
    feedback: str | None = None


class ContactChangeRequestBody(BaseModel):
    channel: Literal["email", "phone"]
    identifier: str

    @field_validator("identifier", mode="before")
    @classmethod
    def _normalize_identifier(cls, value: object, info) -> object:
        if info.data.get("channel") == "email":
            return single_mailbox(normalize_email(value))
        # Phone: the same canonical form the sign-in side stores, so a changed number is found again by any spelling.
        return normalize_phone(value.strip() if isinstance(value, str) else value)


class ContactChangeVerifyBody(ContactChangeRequestBody):
    otp: str


class HeadChangeStartCodeBody(BaseModel):
    to_member_id: uuid.UUID


class HeadChangeStartBody(BaseModel):
    to_member_id: uuid.UUID
    current_head_code: str


class HeadChangeVerifyBody(BaseModel):
    request_id: uuid.UUID
    party: Literal["current", "new"]
    channel: Literal["email", "phone"]
    code: str


class HeadChangeResendBody(BaseModel):
    request_id: uuid.UUID
    party: Literal["current", "new"]
    channel: Literal["email", "phone"]


class HeadChangeCompleteBody(BaseModel):
    request_id: uuid.UUID


class HeadChangeCodeResponse(BaseModel):
    party: Literal["current", "new"]
    channel: Literal["email", "phone"]
    verified: bool
    otp: str | None = None


class HeadChangeStatusResponse(BaseModel):
    request_id: uuid.UUID
    status: Literal["pending", "ready", "cancelled", "expired"]
    expires_in_seconds: int
    verified_count: int
    ready: bool
    current_email_verified: bool
    current_phone_verified: bool
    new_email_verified: bool
    new_phone_verified: bool


class HeadChangeStartResponse(BaseModel):
    request: HeadChangeStatusResponse
    codes: list[HeadChangeCodeResponse]


class HeadChangeResendResponse(BaseModel):
    request: HeadChangeStatusResponse
    code: HeadChangeCodeResponse


class PendingHeadChangeResponse(BaseModel):
    request: HeadChangeStatusResponse | None


class HeadChangeCompleteResponse(BaseModel):
    status: Literal["completed"]
    logout_required: bool
    discarded_review: bool = False


class ContactChangeReverseBody(BaseModel):
    token: str


class HeadChangeUndoBody(BaseModel):
    token: str


class HeadChangeUndoResponse(BaseModel):
    status: Literal["undone"]


class MemberEligibilityItem(BaseModel):
    member_id: str
    reasons: list[str]
    waiting_cams_request: bool = False


class HeadChangeEligibilityResponse(BaseModel):
    members: list[MemberEligibilityItem]


class HeadChangePreviewOldHeadResponse(BaseModel):
    member_id: str
    name: str


class HeadChangePreviewNewHeadResponse(BaseModel):
    member_id: str
    name: str
    email: str
    phone_number: str


class HeadChangePreviewMemberResponse(BaseModel):
    member_id: str
    name: str
    label_before: str | None
    label_before_other: str | None
    label_after: str | None
    label_after_other: str | None
    review_recommended: bool
    cleared: bool


class HeadChangePreviewResponse(BaseModel):
    request_id: str
    old_head: HeadChangePreviewOldHeadResponse
    new_head: HeadChangePreviewNewHeadResponse
    old_head_new_label: str | None
    members: list[HeadChangePreviewMemberResponse]
    everyone_signed_out: bool = True


