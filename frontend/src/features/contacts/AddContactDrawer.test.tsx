import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./contactsApi";
import { contactsCopy as copy } from "./contactsCopy";
import { drawerTitle, maskPhone } from "./contactsLogic";
import type { ContactDraft, ContactRole, FieldSource } from "./contactsTypes";
import { fxContacts, fxDrawerDistributor, fxDrawerRia, fxDrawerBank, fxDrawerAmfiDown } from "./fixtures/contactsFixtures";
import { AddContactDrawer } from "./AddContactDrawer";

vi.mock("./contactsApi", () => ({
  draftFromArn: vi.fn(), lookupReg: vi.fn(), lookupName: vi.fn(),
  getEscalationDirectory: vi.fn(), createContact: vi.fn(),
}));
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.draftFromArn).mockResolvedValue(structuredClone(fxDrawerDistributor.draft));
  vi.mocked(api.lookupReg).mockResolvedValue(structuredClone(fxDrawerRia.lookup));
  vi.mocked(api.lookupName).mockResolvedValue([]);
  vi.mocked(api.getEscalationDirectory).mockResolvedValue(structuredClone(fxDrawerBank.banks));
  vi.mocked(api.createContact).mockResolvedValue(structuredClone(fxContacts.contacts[0]));
});
// Task 12 contract: suggestion loads via draftFromArn; initialDraft seeds manual entry.
function drawer(role: ContactRole, initialDraft?: ContactDraft, suggestion?: typeof fxDrawerDistributor.suggestion) {
  const onClose = vi.fn();
  const onSaved = vi.fn();
  render(<TestScopeProvider><AddContactDrawer initialRole={role} initialDraft={initialDraft} suggestion={suggestion} onClose={onClose} onSaved={onSaved} /></TestScopeProvider>);
  return { onClose, onSaved };
}
function field(name: string) { return screen.getByTestId(`mf-c-field-${name}`); }
function input(name: string): HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement {
  const region = field(name);
  const control = region.matches("input,select,textarea") ? region : region.querySelector("input,select,textarea");
  if (!(control instanceof HTMLInputElement || control instanceof HTMLSelectElement || control instanceof HTMLTextAreaElement)) throw new Error(`Missing control: ${name}`);
  return control;
}
function tag(name: string, source: FieldSource, label: string) {
  const node = within(field(name)).getByTestId("mf-c-field-tag");
  expect(node).toHaveAttribute("data-source", source);
  expect(node).toHaveTextContent(label);
}
function displayed(name: string): string {
  const region = field(name);
  const values = Array.from(region.querySelectorAll("input,textarea")).map(node => (node as HTMLInputElement).value);
  if (region instanceof HTMLInputElement) values.push(region.value);
  return region.textContent + values.join(" ");
}

it("state 3: Add distributor, four funds, info banner and field provenance", async () => {
  drawer("mf_distributor", undefined, fxDrawerDistributor.suggestion);
  await waitFor(() => expect(api.draftFromArn).toHaveBeenCalledWith("ARN-112233"));
  await waitFor(() => expect(input("name")).toHaveValue("Sharma Wealth Services"));
  const dialog = screen.getByTestId("mf-c-drawer");
  expect(dialog).toHaveAttribute("role", "dialog");
  expect(dialog).toHaveAttribute("aria-modal", "true");
  expect(screen.getByRole("heading", { name: "Add distributor" })).toBeInTheDocument();
  expect(screen.getByText("From your folios: 4 funds held through this ARN.")).toBeInTheDocument();
  expect(screen.getByTestId("mf-c-drawer-banner")).toHaveAttribute("data-tone", "info");
  expect(screen.getByTestId("mf-c-drawer-banner")).toHaveTextContent(copy.drawerInfo);
  for (const label of ["AMFI", "SEBI", "Directory", "You"]) {
    expect(within(screen.getByTestId("mf-c-drawer-banner")).getByText(label).tagName).toMatch(/^(B|STRONG)$/);
  }
  for (const name of ["name", "reg", "phone", "email", "firm", "address"]) tag(name, "amfi", "AMFI");
  tag("whatsapp", "auto", "Auto");
  tag("unresolved", "directory", "Directory");
  expect(field("unresolved")).toHaveTextContent("Alpha MF & Beacon MF investor service → AMFI");
  expect(field("unresolved").querySelector("input,textarea,select")).toBeNull();
  expect(displayed("phone")).toContain("+91 98•• ••• 210");
  expect(displayed("phone")).not.toContain(fxDrawerDistributor.draft.phone);
  expect(displayed("email")).not.toContain(fxDrawerDistributor.draft.email);
  expect(displayed("email")).toContain("•");
  expect(field("whatsapp")).toHaveTextContent("Same as phone");
  expect(field("role")).toHaveTextContent("MF distributor");
  expect(field("for")).toHaveTextContent("Whole family");
  fireEvent.click(screen.getByTestId("mf-c-drawer-save"));
  await waitFor(() => expect(api.createContact).toHaveBeenCalledWith(expect.objectContaining({
    household_member_id: null, phone: fxDrawerDistributor.draft.phone, email: fxDrawerDistributor.draft.email,
  })));
  for (const button of within(dialog).getAllByRole("button")) {
    expect(button).toHaveAttribute("data-clickable");
    expect(button.getAttribute("data-effect")).toBeTruthy();
  }
});

it("state 4: entering INA000012345 looks up SEBI and shows its register date", async () => {
  drawer("ria", { ...structuredClone(fxDrawerRia.draft), registration_id: "", name: "" });
  expect(screen.getByRole("heading", { name: "Add advisor" })).toBeInTheDocument();
  expect(screen.getByText("Type a SEBI registration number or a name.")).toBeInTheDocument();
  fireEvent.change(input("reg"), { target: { value: "INA000012345" } });
  fireEvent.blur(input("reg"));
  await waitFor(() => expect(api.lookupReg).toHaveBeenCalledWith("INA000012345"));
  expect(await screen.findByTestId("mf-c-reg-found")).toHaveTextContent("Found · valid");
  expect(screen.getByTestId("mf-c-reg-hint")).toHaveTextContent("From SEBI's register. Checked on 20 Nov 2026.");
  expect(input("name")).toHaveValue("Vikram Rao");
  for (const name of ["name", "phone", "email", "firm", "address"]) tag(name, "sebi", "SEBI");
  expect(displayed("phone")).toContain("+91 99•• ••• 552");
  expect(displayed("phone")).not.toContain(fxDrawerRia.draft.phone);
  expect(displayed("email")).not.toContain(fxDrawerRia.draft.email);
  expect(displayed("email")).toContain("•");
  expect(field("unresolved")).toHaveTextContent("Compliance officer → SEBI SCORES");
});

it("state 5: picking Example Bank fills the directory line and preserves You fields", async () => {
  drawer("bank_rm", { ...structuredClone(fxDrawerBank.draft), firm: null, escalation: [] });
  expect(screen.getByRole("heading", { name: "Add contact" })).toBeInTheDocument();
  expect(screen.getByText("Bank relationship manager")).toBeInTheDocument();
  await screen.findByRole("option", { name: "Example Bank" });
  fireEvent.change(input("bank"), { target: { value: "Example Bank" } });
  expect(await screen.findByText("Example Bank principal nodal officer → RBI CMS")).toBeInTheDocument();
  tag("bank", "directory", "Directory");
  tag("unresolved", "directory", "Directory");
  for (const name of ["name", "phone", "email"]) tag(name, "you", "You");
  expect(input("name")).toHaveValue("Karan Malhotra");
  expect(displayed("phone")).toContain("+91 97•• ••• 118");
  expect(displayed("phone")).not.toContain(fxDrawerBank.draft.phone);
});

it("state 6: AMFI unavailable keeps the ARN, placeholders and grievance entry; try again reloads", async () => {
  vi.mocked(api.draftFromArn).mockResolvedValue(structuredClone(fxDrawerAmfiDown.draft));
  drawer("mf_distributor", undefined, fxDrawerAmfiDown.suggestion);
  await waitFor(() => expect(api.draftFromArn).toHaveBeenCalledWith("ARN-445566"));
  expect(await screen.findByTestId("mf-c-drawer-banner")).toHaveAttribute("data-tone", "warn");
  expect(screen.getByTestId("mf-c-drawer-banner")).toHaveTextContent("We couldn't find this ARN at AMFI right now. Add the details yourself, or try again later.");
  expect(screen.getByText("From your folios: 1 fund held through this ARN.")).toBeInTheDocument();
  expect(input("reg")).toHaveValue("ARN-445566");
  expect(input("name")).toHaveAttribute("placeholder", "Full name");
  for (const name of ["firm", "phone", "email", "address"]) expect(input(name)).toHaveAttribute("placeholder", "Optional");
  expect(field("whatsapp")).toHaveTextContent("Same as phone?");
  expect(input("grievance")).toHaveAttribute("placeholder", "Where to write if a complaint isn't resolved");
  expect(screen.getByTestId("mf-c-drawer-retry")).toHaveTextContent("try again");
  fireEvent.click(screen.getByTestId("mf-c-drawer-retry"));
  await waitFor(() => expect(api.draftFromArn).toHaveBeenCalledTimes(2));
  expect(api.draftFromArn).toHaveBeenLastCalledWith("ARN-445566");
});

it("bad id warns without blocking Save; Whole family posts null; Escape closes", async () => {
  vi.mocked(api.lookupReg).mockResolvedValue({ ...fxDrawerRia.lookup, status: "not_found", check: { kind: "ria", ok: false, normalised: "INA12" }, fields: {}, field_sources: {}, valid: null });
  const { onClose, onSaved } = drawer("ria", structuredClone(fxDrawerRia.draft));
  fireEvent.change(input("reg"), { target: { value: "INA12" } });
  fireEvent.blur(input("reg"));
  expect(await screen.findByTestId("mf-c-reg-warning")).toHaveTextContent(copy.formatWarning);
  const save = screen.getByTestId("mf-c-drawer-save");
  expect(save).toHaveTextContent("Save contact");
  expect(save).toBeEnabled();
  fireEvent.click(save);
  await waitFor(() => expect(api.createContact).toHaveBeenCalledWith(expect.objectContaining({ household_member_id: null, registration_id: "INA12" })));
  await waitFor(() => expect(onSaved).toHaveBeenCalledWith(fxContacts.contacts[0]));
  fireEvent.keyDown(screen.getByTestId("mf-c-drawer"), { key: "Escape" });
  expect(onClose).toHaveBeenCalled();
});

it.each(["mf-c-drawer-close", "mf-c-drawer-cancel"])("%s closes the drawer", id => {
  const { onClose } = drawer("bank_rm", structuredClone(fxDrawerBank.draft));
  fireEvent.click(screen.getByTestId(id));
  expect(onClose).toHaveBeenCalledOnce();
});

it("masks phones and selects drawer titles without changing Task 9 names", () => {
  expect(maskPhone("+919876543210")).toBe("+91 98•• ••• 210");
  expect(maskPhone("919987654552")).toBe("+91 99•• ••• 552");
  expect(maskPhone(null)).toBe("");
  expect(maskPhone(undefined)).toBe("");
  expect(maskPhone("")).toBe("");
  expect(maskPhone("09876543210")).toBe("+91 98•• ••• 210");
  expect(maskPhone("020 2567 1234")).not.toContain("02025671234");
  expect(drawerTitle("mf_distributor")).toBe("Add distributor");
  expect(drawerTitle("ria")).toBe("Add advisor");
  expect(drawerTitle("bank_rm")).toBe("Add contact");
  expect(copy.drawerFolios(1)).toBe("From your folios: 1 fund held through this ARN.");
  expect(copy.drawerFolios(4)).toBe("From your folios: 4 funds held through this ARN.");
  expect(copy.registerAsOf("20 Nov 2026")).toBe("From SEBI's register. Checked on 20 Nov 2026.");
});
