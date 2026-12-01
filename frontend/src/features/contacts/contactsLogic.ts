import { contactsCopy } from "./contactsCopy";
import type { ContactOut, ContactRole, EmailDraft, EscalationStep } from "./contactsTypes";

export function escalationLine(steps: readonly EscalationStep[], mode: "card" | "drawer"): string {
  const copy = contactsCopy;
  const parts: string[] = [];
  for (let i = 0; i < steps.length; i++) {
    const step = steps[i];
    if (step.kind === "amc") {
      const names = [step.name];
      if (mode === "drawer") {
        while (steps[i + 1]?.kind === "amc") names.push(steps[++i].name);
      }
      parts.push(copy.investorService(names.join(copy.amcJoin)));
    } else if (step.kind === "compliance") {
      parts.push(mode === "drawer" ? copy.drawerComplianceOfficer : copy.complianceOfficer(step.name));
    } else if (step.kind === "bank") {
      parts.push(copy.principalNodalOfficer(step.name));
    } else if (step.kind === "insurer") {
      parts.push(copy.insurerGrievanceOfficer);
    } else {
      parts.push(step.name);
    }
  }
  return parts.join(mode === "card" ? copy.cardJoin : copy.drawerJoin);
}
export function telHref(phone: string): string {
  return `tel:${phone.replace(/[^+\d]/g, "")}`;
}
export function waHref(phone: string): string {
  return `https://wa.me/${phone.replace(/\D/g, "")}`;
}
export function mailtoHref(draft: EmailDraft, copy: typeof contactsCopy): string {
  const subject = copy.emailSubject(draft.folios[0]?.[0] ?? "");
  const body = [copy.emailGreeting(draft.contact_name), "", copy.emailRequest, ...draft.folios.map(([folio, fund]) => `${folio} · ${fund}`)].join("\n");
  return `mailto:${encodeURIComponent(draft.to)}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
export function roleCounts(contacts: readonly ContactOut[]): Record<ContactRole | "all", number> {
  const counts: Record<ContactRole | "all", number> = { all: contacts.length, mf_distributor: 0, ria: 0, ca: 0, insurance_agent: 0, bank_rm: 0, stockbroker: 0, pms_aif: 0 };
  for (const contact of contacts) counts[contact.role]++;
  return counts;
}
