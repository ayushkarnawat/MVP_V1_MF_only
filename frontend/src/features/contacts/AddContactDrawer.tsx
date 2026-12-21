import { useCallback, useEffect, useState } from "react";
import { ChevronDown, CircleCheck, Info, TriangleAlert, X } from "lucide-react";
import { useScope } from "@/shell";
import { FieldSourceTag } from "./FieldSourceTag";
import { createContact, draftFromArn, getEscalationDirectory, lookupReg, updateContact } from "./contactsApi";
import { contactsCopy } from "./contactsCopy";
import { drawerTitle, escalationLine, maskPhone } from "./contactsLogic";
import type {
  ArnSuggestion,
  ContactDraft,
  ContactIn,
  ContactOut,
  ContactRole,
  ContactSource,
  EscalationStep,
  FieldSource,
  LookupResult,
} from "./contactsTypes";
import styles from "./contacts.module.css";

interface AddContactDrawerProps {
  initialRole?: ContactRole;
  initialDraft?: ContactDraft;
  suggestion?: ArnSuggestion;
  contact?: ContactOut;
  onClose: () => void;
  onSaved: (saved: ContactOut) => void;
}

const ROLE_OPTIONS: readonly ContactRole[] = [
  "mf_distributor",
  "ria",
  "bank_rm",
  "ca",
  "insurance_agent",
  "stockbroker",
  "pms_aif",
];

function maskEmail(email: string | null | undefined): string {
  if (!email) return "";
  const at = email.indexOf("@");
  if (at <= 0) return "••••";
  const local = email.slice(0, at);
  const domain = email.slice(at + 1);
  return `${local.slice(0, Math.min(2, local.length))}••••@${domain}`;
}

function formatRegisterDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" }).format(date);
}

export function AddContactDrawer({
  initialRole = "mf_distributor",
  initialDraft,
  suggestion,
  contact,
  onClose,
  onSaved,
}: AddContactDrawerProps) {
  const { members } = useScope();
  const seed = contact ?? initialDraft;

  const [role, setRole] = useState<ContactRole>(seed?.role ?? initialRole);
  const [memberId, setMemberId] = useState<string>(seed?.household_member_id ?? "");
  const [name, setName] = useState<string>(seed?.name ?? "");
  const [reg, setReg] = useState<string>(seed?.registration_id ?? suggestion?.arn ?? "");
  const [firm, setFirm] = useState<string>(seed?.firm ?? "");
  const [phone, setPhone] = useState<string>(seed?.phone ?? "");
  const [phoneEdited, setPhoneEdited] = useState<boolean>(false);
  const [whatsappSameAsPhone, setWhatsappSameAsPhone] = useState<boolean>(seed?.whatsapp_same_as_phone ?? true);
  const [whatsapp, setWhatsapp] = useState<string>(seed?.whatsapp ?? "");
  const [email, setEmail] = useState<string>(seed?.email ?? "");
  const [emailEdited, setEmailEdited] = useState<boolean>(false);
  const [address, setAddress] = useState<string>(seed?.office_address ?? "");
  const [grievance, setGrievance] = useState<string>(seed?.grievance_email ?? "");
  const [source, setSource] = useState<ContactSource>(seed?.source ?? "manual");
  const [fieldSources, setFieldSources] = useState<Record<string, FieldSource>>(seed?.field_sources ?? {});
  const [escalation, setEscalation] = useState<EscalationStep[]>(seed?.escalation ?? []);
  const [formatWarning, setFormatWarning] = useState<boolean>(seed?.format_warning ?? false);

  const [amfiUnavailable, setAmfiUnavailable] = useState<boolean>(suggestion?.amfi === "unavailable");
  const [lookupResult, setLookupResult] = useState<LookupResult | null>(null);
  const [bankDirectory, setBankDirectory] = useState<EscalationStep[]>([]);
  const [saving, setSaving] = useState<boolean>(false);
  const [saveError, setSaveError] = useState<boolean>(false);

  const applyDraft = useCallback((draft: ContactDraft) => {
    setRole(draft.role);
    setMemberId(draft.household_member_id ?? "");
    setName(draft.name ?? "");
    setReg(draft.registration_id ?? "");
    setFirm(draft.firm ?? "");
    setPhone(draft.phone ?? "");
    setPhoneEdited(false);
    setWhatsappSameAsPhone(draft.whatsapp_same_as_phone ?? true);
    setWhatsapp(draft.whatsapp ?? "");
    setEmail(draft.email ?? "");
    setEmailEdited(false);
    setAddress(draft.office_address ?? "");
    setGrievance(draft.grievance_email ?? "");
    setSource(draft.source ?? "manual");
    setFieldSources(draft.field_sources ?? {});
    setEscalation(draft.escalation ?? []);
    setFormatWarning(draft.format_warning ?? false);
  }, []);

  const loadArnDraft = useCallback(
    async (arn: string) => {
      try {
        const draft = await draftFromArn(arn);
        applyDraft(draft);
        const unavailable = draft.source === "manual" && !draft.name && Object.keys(draft.field_sources).length === 0;
        setAmfiUnavailable(unavailable);
      } catch {
        setAmfiUnavailable(true);
      }
    },
    [applyDraft],
  );

  useEffect(() => {
    if (suggestion?.arn) {
      void loadArnDraft(suggestion.arn);
    }
  }, [suggestion?.arn, loadArnDraft]);

  useEffect(() => {
    if (role !== "bank_rm") return;
    let active = true;
    void getEscalationDirectory("bank")
      .then((steps) => {
        if (active) setBankDirectory(steps);
      })
      .catch(() => {
        if (active) setBankDirectory([]);
      });
    return () => {
      active = false;
    };
  }, [role]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  const handleRegBlur = async () => {
    const trimmed = reg.trim();
    if (!trimmed) {
      setLookupResult(null);
      setFormatWarning(false);
      return;
    }
    if (suggestion && !fieldSources.registration_id && amfiUnavailable) return;
    if (role !== "ria" && !trimmed.toUpperCase().startsWith("IN")) return;
    try {
      const result = await lookupReg(trimmed);
      setLookupResult(result);
      setFormatWarning(!result.check.ok);
      if (result.check.normalised) setReg(result.check.normalised);
      if (result.status === "found") {
        if (result.fields.name) setName(result.fields.name);
        if (result.fields.firm !== undefined) setFirm(result.fields.firm ?? "");
        if (result.fields.phone !== undefined) {
          setPhone(result.fields.phone ?? "");
          setPhoneEdited(false);
        }
        if (result.fields.email !== undefined) {
          setEmail(result.fields.email ?? "");
          setEmailEdited(false);
        }
        if (result.fields.office_address !== undefined) setAddress(result.fields.office_address ?? "");
        if (result.fields.source) setSource(result.fields.source);
        setFieldSources((prev) => ({ ...prev, ...result.field_sources }));
      }
    } catch {
      setLookupResult(null);
    }
  };

  const handleBankChange = (bankName: string) => {
    setFirm(bankName);
    if (!bankName) {
      setEscalation([]);
      return;
    }
    const bankStep = bankDirectory.find((step) => step.kind === "bank" && step.name === bankName);
    const regulators = bankDirectory.filter((step) => step.kind === "regulator");
    if (bankStep) {
      setEscalation([bankStep, ...regulators]);
    }
    setFieldSources((prev) => ({ ...prev, firm: "directory", escalation: "directory" }));
  };

  const handleSave = async () => {
    setSaving(true);
    setSaveError(false);
    const payload: ContactIn = {
      household_member_id: memberId || null,
      role,
      name: name.trim(),
      firm: firm.trim() || null,
      phone: phone.trim() || null,
      whatsapp: whatsappSameAsPhone ? phone.trim() || null : whatsapp.trim() || null,
      email: email.trim() || null,
      office_address: address.trim() || null,
      registration_id: reg.trim() || null,
      grievance_email: grievance.trim() || null,
      source,
      whatsapp_same_as_phone: whatsappSameAsPhone,
    };
    try {
      const saved = contact ? await updateContact(contact.id, payload) : await createContact(payload);
      onSaved(saved);
    } catch {
      setSaveError(true);
    } finally {
      setSaving(false);
    }
  };

  const title = contact ? contactsCopy.edit : drawerTitle(role);
  const subtitle = suggestion
    ? contactsCopy.drawerFolios(suggestion.fund_count)
    : role === "ria"
      ? contactsCopy.drawerRiaSubtitle
      : role === "bank_rm"
        ? contactsCopy.drawerBankSubtitle
        : contactsCopy.drawerRoles[role];

  const bankOptions = bankDirectory.filter((step) => step.kind === "bank");
  const phoneDisplay = !phoneEdited && phone ? maskPhone(phone) : phone;
  const emailDisplay = !emailEdited && email ? maskEmail(email) : email;

  return (
    <>
      <div className={styles.drawerOverlay} onClick={onClose} aria-hidden="true" />
      <div
        data-testid="mf-c-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-c-drawer-title"
        onKeyDown={(event) => {
          if (event.key === "Escape") onClose();
        }}
        className={styles.drawer}
      >
        <div className={styles.drawerHead}>
          <div>
            <h2 id="mf-c-drawer-title" className={styles.drawerTitle}>
              {title}
            </h2>
            <div className={styles.drawerSubtitle}>{subtitle}</div>
          </div>
          <button
            type="button"
            data-testid="mf-c-drawer-close"
            data-clickable=""
            data-effect="close"
            aria-label={contactsCopy.cancel}
            onClick={onClose}
            className={styles.drawerCloseBtn}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        {amfiUnavailable ? (
          <div data-testid="mf-c-drawer-banner" data-tone="warn" className={`${styles.banner} ${styles.bannerWarn}`}>
            <TriangleAlert size={16} aria-hidden="true" />
            <span>
              {contactsCopy.drawerAmfiDownBefore}
              <button
                type="button"
                data-testid="mf-c-drawer-retry"
                data-clickable=""
                data-effect="retry"
                onClick={() => {
                  if (suggestion?.arn) void loadArnDraft(suggestion.arn);
                }}
                className={styles.bannerRetryBtn}
              >
                {contactsCopy.drawerRetry}
              </button>
              {contactsCopy.drawerAmfiDownAfter}
            </span>
          </div>
        ) : role !== "ria" ? (
          <div data-testid="mf-c-drawer-banner" data-tone="info" className={`${styles.banner} ${styles.bannerInfo}`}>
            <Info size={16} aria-hidden="true" />
            <span>
              {contactsCopy.drawerInfoBefore}
              <b>{contactsCopy.fieldSources.amfi}</b>
              {contactsCopy.drawerInfoComma}
              <b>{contactsCopy.fieldSources.sebi}</b>
              {contactsCopy.drawerInfoOr}
              <b>{contactsCopy.fieldSources.directory}</b>
              {contactsCopy.drawerInfoMiddle}
              <b>{contactsCopy.fieldSources.you}</b>
              {contactsCopy.drawerInfoAfter}
            </span>
          </div>
        ) : null}

        <div className={styles.drawerBody}>
          <div className={styles.fieldPair}>
            <div data-testid="mf-c-field-role" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-role" className={styles.fieldLabel}>
                {contactsCopy.fieldLabels.role}
              </label>
              <div className={styles.selectWrap}>
                <select
                  id="mf-c-input-role"
                  value={role}
                  onChange={(event) => setRole(event.target.value as ContactRole)}
                  className={styles.drawerSelect}
                >
                  {ROLE_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {contactsCopy.drawerRoles[opt]}
                    </option>
                  ))}
                </select>
                <ChevronDown size={16} aria-hidden="true" className={styles.selectChevron} />
              </div>
            </div>

            <div data-testid="mf-c-field-for" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-for" className={styles.fieldLabel}>
                {contactsCopy.fieldLabels.for}
              </label>
              <div className={styles.selectWrap}>
                <select
                  id="mf-c-input-for"
                  value={memberId}
                  onChange={(event) => setMemberId(event.target.value)}
                  className={styles.drawerSelect}
                >
                  <option value="">{contactsCopy.wholeFamily}</option>
                  {members.map((member) => (
                    <option key={member.id} value={member.id}>
                      {member.name}
                    </option>
                  ))}
                </select>
                <ChevronDown size={16} aria-hidden="true" className={styles.selectChevron} />
              </div>
            </div>
          </div>

          {role === "ria" ? (
            <div data-testid="mf-c-field-reg" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-reg" className={styles.fieldLabel}>
                {contactsCopy.sebiRegistration}
                {fieldSources.registration_id ? <FieldSourceTag source={fieldSources.registration_id} /> : null}
              </label>
              <div className={`${styles.drawerInputWrap} ${formatWarning ? styles.drawerInputWarn : ""}`}>
                <input
                  id="mf-c-input-reg"
                  type="text"
                  value={reg}
                  onChange={(event) => setReg(event.target.value)}
                  onBlur={() => void handleRegBlur()}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerInput}
                />
                {lookupResult?.status === "found" && lookupResult.valid ? (
                  <span data-testid="mf-c-reg-found" className={`${styles.chip} ${styles.chipPos}`}>
                    <CircleCheck size={12} aria-hidden="true" />
                    {contactsCopy.foundValid}
                  </span>
                ) : null}
              </div>
              {lookupResult?.status === "found" && lookupResult.register_as_of ? (
                <div data-testid="mf-c-reg-hint" className={styles.fieldHint}>
                  {contactsCopy.registerAsOf(formatRegisterDate(lookupResult.register_as_of))}
                </div>
              ) : null}
              {lookupResult?.status === "not_found" && lookupResult.check.ok ? (
                <div data-testid="mf-c-reg-hint" className={styles.fieldHint}>
                  {contactsCopy.sebiNotFound}
                </div>
              ) : null}
              {formatWarning ? (
                <div data-testid="mf-c-reg-warning" role="alert" className={`${styles.fieldHint} ${styles.fieldHintWarn}`}>
                  {contactsCopy.formatWarning}
                </div>
              ) : null}
            </div>
          ) : null}

          {role === "bank_rm" ? (
            <div data-testid="mf-c-field-bank" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-bank" className={styles.fieldLabel}>
                {contactsCopy.fieldLabels.bank}
                {fieldSources.firm ? <FieldSourceTag source={fieldSources.firm} /> : null}
              </label>
              <div className={styles.selectWrap}>
                <select
                  id="mf-c-input-bank"
                  value={firm}
                  onChange={(event) => handleBankChange(event.target.value)}
                  className={styles.drawerSelect}
                >
                  <option value="">{contactsCopy.optionalPlaceholder}</option>
                  {bankOptions.map((bank) => (
                    <option key={bank.name} value={bank.name}>
                      {bank.name}
                    </option>
                  ))}
                </select>
                <ChevronDown size={16} aria-hidden="true" className={styles.selectChevron} />
              </div>
            </div>
          ) : null}

          <div data-testid="mf-c-field-name" className={styles.fieldGroup}>
            <label htmlFor="mf-c-input-name" className={styles.fieldLabel}>
              {contactsCopy.fieldLabels.name}
              {fieldSources.name ? <FieldSourceTag source={fieldSources.name} /> : null}
            </label>
            <input
              id="mf-c-input-name"
              type="text"
              value={name}
              onChange={(event) => {
                setName(event.target.value);
                setFieldSources((prev) => ({ ...prev, name: "you" }));
              }}
              placeholder={contactsCopy.fullNamePlaceholder}
              className={styles.drawerControl}
            />
          </div>

          {role !== "ria" && role !== "bank_rm" ? (
            <div data-testid="mf-c-field-reg" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-reg" className={styles.fieldLabel}>
                {contactsCopy.fieldLabels.reg}
                {fieldSources.registration_id ? <FieldSourceTag source={fieldSources.registration_id} /> : null}
              </label>
              <input
                id="mf-c-input-reg"
                type="text"
                value={reg}
                onChange={(event) => {
                  setReg(event.target.value);
                  setFieldSources((prev) => ({ ...prev, registration_id: "you" }));
                }}
                onBlur={() => void handleRegBlur()}
                placeholder={contactsCopy.optionalPlaceholder}
                className={styles.drawerControl}
              />
              {formatWarning ? (
                <div data-testid="mf-c-reg-warning" role="alert" className={`${styles.fieldHint} ${styles.fieldHintWarn}`}>
                  {contactsCopy.formatWarning}
                </div>
              ) : null}
            </div>
          ) : null}

          {role === "ria" ? (
            <div className={styles.fieldPair}>
              <div data-testid="mf-c-field-firm" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-firm" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.firm}
                  {fieldSources.firm ? <FieldSourceTag source={fieldSources.firm} /> : null}
                </label>
                <input
                  id="mf-c-input-firm"
                  type="text"
                  value={firm}
                  onChange={(event) => {
                    setFirm(event.target.value);
                    setFieldSources((prev) => ({ ...prev, firm: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>

              <div data-testid="mf-c-field-phone" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-phone" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.phone}
                  {fieldSources.phone ? <FieldSourceTag source={fieldSources.phone} /> : null}
                </label>
                <input
                  id="mf-c-input-phone"
                  type="text"
                  value={phoneDisplay}
                  onChange={(event) => {
                    setPhoneEdited(true);
                    setPhone(event.target.value);
                    setFieldSources((prev) => ({ ...prev, phone: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>

              <div data-testid="mf-c-field-email" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-email" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.email}
                  {fieldSources.email ? <FieldSourceTag source={fieldSources.email} /> : null}
                </label>
                <input
                  id="mf-c-input-email"
                  type="email"
                  value={emailDisplay}
                  onChange={(event) => {
                    setEmailEdited(true);
                    setEmail(event.target.value);
                    setFieldSources((prev) => ({ ...prev, email: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>

              <div data-testid="mf-c-field-whatsapp" className={styles.fieldGroup}>
                <div className={styles.fieldLabel}>
                  <span>{contactsCopy.fieldLabels.whatsapp}</span>
                  {whatsappSameAsPhone && fieldSources.whatsapp ? (
                    <FieldSourceTag source={fieldSources.whatsapp} />
                  ) : null}
                </div>
                {whatsappSameAsPhone ? (
                  <button
                    type="button"
                    data-clickable=""
                    data-effect="toggle"
                    aria-label={contactsCopy.differentWhatsappNumber}
                    onClick={() => setWhatsappSameAsPhone(false)}
                    className={styles.whatsappToggle}
                  >
                    <span>{phone ? contactsCopy.sameAsPhone : contactsCopy.sameAsPhoneQuestion}</span>
                  </button>
                ) : (
                  <div className={styles.drawerInputWrap}>
                    <input
                      type="text"
                      value={whatsapp}
                      onChange={(event) => setWhatsapp(event.target.value)}
                      placeholder={contactsCopy.optionalPlaceholder}
                      aria-label={contactsCopy.fieldLabels.whatsapp}
                      className={styles.drawerInput}
                    />
                    <button
                      type="button"
                      data-clickable=""
                      data-effect="toggle"
                      onClick={() => setWhatsappSameAsPhone(true)}
                      className={styles.whatsappResetBtn}
                    >
                      {contactsCopy.sameAsPhone}
                    </button>
                  </div>
                )}
              </div>
            </div>
          ) : role === "bank_rm" ? (
            <>
              <div className={styles.fieldPair}>
                <div data-testid="mf-c-field-phone" className={styles.fieldGroup}>
                  <label htmlFor="mf-c-input-phone" className={styles.fieldLabel}>
                    {contactsCopy.fieldLabels.phone}
                    {fieldSources.phone ? <FieldSourceTag source={fieldSources.phone} /> : null}
                  </label>
                  <input
                    id="mf-c-input-phone"
                    type="text"
                    value={phoneDisplay}
                    onChange={(event) => {
                      setPhoneEdited(true);
                      setPhone(event.target.value);
                      setFieldSources((prev) => ({ ...prev, phone: "you" }));
                    }}
                    placeholder={contactsCopy.optionalPlaceholder}
                    className={styles.drawerControl}
                  />
                </div>

                <div data-testid="mf-c-field-whatsapp" className={styles.fieldGroup}>
                  <div className={styles.fieldLabel}>
                    <span>{contactsCopy.fieldLabels.whatsapp}</span>
                    {whatsappSameAsPhone && fieldSources.whatsapp ? (
                      <FieldSourceTag source={fieldSources.whatsapp} />
                    ) : null}
                  </div>
                  {whatsappSameAsPhone ? (
                    <button
                      type="button"
                      data-clickable=""
                      data-effect="toggle"
                      aria-label={contactsCopy.differentWhatsappNumber}
                      onClick={() => setWhatsappSameAsPhone(false)}
                      className={styles.whatsappToggle}
                    >
                      <span>{phone ? contactsCopy.sameAsPhone : contactsCopy.sameAsPhoneQuestion}</span>
                    </button>
                  ) : (
                    <div className={styles.drawerInputWrap}>
                      <input
                        type="text"
                        value={whatsapp}
                        onChange={(event) => setWhatsapp(event.target.value)}
                        placeholder={contactsCopy.optionalPlaceholder}
                        aria-label={contactsCopy.fieldLabels.whatsapp}
                        className={styles.drawerInput}
                      />
                      <button
                        type="button"
                        data-clickable=""
                        data-effect="toggle"
                        onClick={() => setWhatsappSameAsPhone(true)}
                        className={styles.whatsappResetBtn}
                      >
                        {contactsCopy.sameAsPhone}
                      </button>
                    </div>
                  )}
                </div>
              </div>

              <div data-testid="mf-c-field-email" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-email" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.email}
                  {fieldSources.email ? <FieldSourceTag source={fieldSources.email} /> : null}
                </label>
                <input
                  id="mf-c-input-email"
                  type="email"
                  value={emailDisplay}
                  onChange={(event) => {
                    setEmailEdited(true);
                    setEmail(event.target.value);
                    setFieldSources((prev) => ({ ...prev, email: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>
            </>
          ) : (
            <div className={styles.fieldPair}>
              <div data-testid="mf-c-field-firm" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-firm" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.firm}
                  {fieldSources.firm ? <FieldSourceTag source={fieldSources.firm} /> : null}
                </label>
                <input
                  id="mf-c-input-firm"
                  type="text"
                  value={firm}
                  onChange={(event) => {
                    setFirm(event.target.value);
                    setFieldSources((prev) => ({ ...prev, firm: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>

              <div data-testid="mf-c-field-phone" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-phone" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.phone}
                  {fieldSources.phone ? <FieldSourceTag source={fieldSources.phone} /> : null}
                </label>
                <input
                  id="mf-c-input-phone"
                  type="text"
                  value={phoneDisplay}
                  onChange={(event) => {
                    setPhoneEdited(true);
                    setPhone(event.target.value);
                    setFieldSources((prev) => ({ ...prev, phone: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>

              <div data-testid="mf-c-field-whatsapp" className={styles.fieldGroup}>
                <div className={styles.fieldLabel}>
                  <span>{contactsCopy.fieldLabels.whatsapp}</span>
                  {whatsappSameAsPhone && fieldSources.whatsapp ? (
                    <FieldSourceTag source={fieldSources.whatsapp} />
                  ) : null}
                </div>
                {whatsappSameAsPhone ? (
                  <button
                    type="button"
                    data-clickable=""
                    data-effect="toggle"
                    aria-label={contactsCopy.differentWhatsappNumber}
                    onClick={() => setWhatsappSameAsPhone(false)}
                    className={styles.whatsappToggle}
                  >
                    <span>{phone ? contactsCopy.sameAsPhone : contactsCopy.sameAsPhoneQuestion}</span>
                  </button>
                ) : (
                  <div className={styles.drawerInputWrap}>
                    <input
                      type="text"
                      value={whatsapp}
                      onChange={(event) => setWhatsapp(event.target.value)}
                      placeholder={contactsCopy.optionalPlaceholder}
                      aria-label={contactsCopy.fieldLabels.whatsapp}
                      className={styles.drawerInput}
                    />
                    <button
                      type="button"
                      data-clickable=""
                      data-effect="toggle"
                      onClick={() => setWhatsappSameAsPhone(true)}
                      className={styles.whatsappResetBtn}
                    >
                      {contactsCopy.sameAsPhone}
                    </button>
                  </div>
                )}
              </div>

              <div data-testid="mf-c-field-email" className={styles.fieldGroup}>
                <label htmlFor="mf-c-input-email" className={styles.fieldLabel}>
                  {contactsCopy.fieldLabels.email}
                  {fieldSources.email ? <FieldSourceTag source={fieldSources.email} /> : null}
                </label>
                <input
                  id="mf-c-input-email"
                  type="email"
                  value={emailDisplay}
                  onChange={(event) => {
                    setEmailEdited(true);
                    setEmail(event.target.value);
                    setFieldSources((prev) => ({ ...prev, email: "you" }));
                  }}
                  placeholder={contactsCopy.optionalPlaceholder}
                  className={styles.drawerControl}
                />
              </div>
            </div>
          )}

          {role !== "bank_rm" ? (
            <div data-testid="mf-c-field-address" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-address" className={styles.fieldLabel}>
                {contactsCopy.fieldLabels.address}
                {fieldSources.office_address ? <FieldSourceTag source={fieldSources.office_address} /> : null}
              </label>
              <input
                id="mf-c-input-address"
                type="text"
                value={address}
                onChange={(event) => {
                  setAddress(event.target.value);
                  setFieldSources((prev) => ({ ...prev, office_address: "you" }));
                }}
                placeholder={contactsCopy.optionalPlaceholder}
                className={styles.drawerControl}
              />
            </div>
          ) : null}

          {escalation.length > 0 ? (
            <div data-testid="mf-c-field-unresolved" className={styles.fieldGroup}>
              <div className={styles.fieldLabel}>
                <span>{contactsCopy.fieldLabels.unresolved}</span>
                <FieldSourceTag source={fieldSources.escalation ?? "directory"} />
              </div>
              <div className={styles.readonlyField}>{escalationLine(escalation, "drawer")}</div>
            </div>
          ) : (
            <div data-testid="mf-c-field-grievance" className={styles.fieldGroup}>
              <label htmlFor="mf-c-input-grievance" className={styles.fieldLabel}>
                {contactsCopy.fieldLabels.grievance}
                {fieldSources.grievance_email ? <FieldSourceTag source={fieldSources.grievance_email} /> : null}
              </label>
              <input
                id="mf-c-input-grievance"
                type="text"
                value={grievance}
                onChange={(event) => {
                  setGrievance(event.target.value);
                  setFieldSources((prev) => ({ ...prev, grievance_email: "you" }));
                }}
                placeholder={contactsCopy.grievancePlaceholder}
                className={styles.drawerControl}
              />
            </div>
          )}

          {saveError ? (
            <div role="alert" className={`${styles.fieldHint} ${styles.fieldHintError}`}>
              {contactsCopy.error}
            </div>
          ) : null}
        </div>

        <div className={styles.drawerFooter}>
          <button
            type="button"
            data-testid="mf-c-drawer-cancel"
            data-clickable=""
            data-effect="close"
            onClick={onClose}
            className={styles.ghostBtn}
          >
            {contactsCopy.cancel}
          </button>
          <button
            type="button"
            data-testid="mf-c-drawer-save"
            data-clickable=""
            data-effect="save"
            disabled={saving}
            onClick={() => void handleSave()}
            className={styles.primaryBtn}
          >
            {contactsCopy.saveContact}
          </button>
        </div>
      </div>
    </>
  );
}
