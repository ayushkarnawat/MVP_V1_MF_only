import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it, vi } from "vitest";
import { ContactCard } from "./ContactCard";
import { fxContacts } from "./fixtures/contactsFixtures";

function card(index: number) {
  return render(<MemoryRouter><ContactCard contact={fxContacts.contacts[index]} onEdit={vi.fn()} onDelete={vi.fn()} /></MemoryRouter>);
}
it("Rakesh: statement source, registration, family, three actions, no menu", () => {
  card(0);
  expect(screen.getByTestId("mf-c-card-role")).toHaveTextContent("MF distributor");
  expect(screen.getByTestId("mf-c-card-from-statement")).toHaveTextContent("From statement");
  expect(screen.getByTestId("mf-c-card-name")).toHaveTextContent("Rakesh Mehta");
  expect(screen.getByTestId("mf-c-card-firm")).toHaveTextContent("Mehta Investments, Pune");
  expect(screen.getByTestId("mf-c-card-reg")).toHaveTextContent("ARN-778899");
  expect(screen.getByTestId("mf-c-card-for")).toHaveTextContent("Whole family");
  expect(screen.queryByTestId("mf-c-card-menu")).not.toBeInTheDocument();
  for (const [id, label, href] of [
    ["mf-c-call", "Call Rakesh Mehta", "tel:+919876543210"],
    ["mf-c-whatsapp", "WhatsApp Rakesh Mehta", "https://wa.me/919876543210"],
    ["mf-c-email", "Email Rakesh Mehta", "mailto:rakesh@example.test"],
  ]) {
    expect(screen.getByTestId(id)).toHaveAttribute("aria-label", label);
    expect(screen.getByTestId(id)).toHaveAttribute("href", href);
  }
  expect(screen.getByTestId("mf-c-card-unresolved")).toHaveTextContent("If unresolved: Alpha MF investor service, then AMFI");
});
it("Sunita: call and chat only; Vikram: member and compliance route", () => {
  const view = card(3);
  expect(screen.getByTestId("mf-c-call")).toBeInTheDocument();
  expect(screen.getByTestId("mf-c-whatsapp")).toBeInTheDocument();
  expect(screen.queryByTestId("mf-c-email")).not.toBeInTheDocument();
  view.unmount();
  card(2);
  expect(screen.getByTestId("mf-c-card-for")).toHaveTextContent("For Priya");
  expect(screen.getByTestId("mf-c-card-unresolved")).toHaveTextContent("Rao Advisory compliance officer, then SEBI SCORES");
  expect(screen.getByTestId("mf-c-card-menu")).toBeInTheDocument();
});
it("does not show raw phone or email as card text", () => {
  const { container } = card(0);
  expect(container.textContent).not.toContain(fxContacts.contacts[0].phone);
  expect(container.textContent).not.toContain(fxContacts.contacts[0].email);
});

import { openNote } from "@/lib/journal/noteIntent";
vi.mock("@/lib/journal/noteIntent", async importOriginal => ({ ...await importOriginal<typeof import("@/lib/journal/noteIntent")>(), openNote: vi.fn() }));
it("Journal wiring: Note a meeting links the contact with advisor_ca type", () => {
  card(0);
  const button = screen.getByTestId("mf-02-note-this");
  expect(button).toHaveAccessibleName("Note a meeting");
  fireEvent.click(button);
  const contact = fxContacts.contacts[0];
  expect(openNote).toHaveBeenLastCalledWith(expect.objectContaining({ source: "contact", typeKey: "advisor_ca", links: [{ kind: "contact", targetId: contact.id, label: contact.name }] }));
});
