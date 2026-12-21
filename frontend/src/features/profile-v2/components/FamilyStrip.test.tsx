import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { HouseholdMember } from "@/features/auth/types";
import { HOUSEHOLD_FIXTURE, HOUSEHOLD_SOLO_FIXTURE } from "../fixtures/members";
import { FamilyStrip } from "./FamilyStrip";

const onManage = vi.fn();
const onAddStatement = vi.fn();
const onSelect = vi.fn();

function mount(members: readonly HouseholdMember[] = HOUSEHOLD_FIXTURE) {
  return render(<FamilyStrip members={members} onManage={onManage} onAddStatement={onAddStatement} onSelect={onSelect} />);
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("FamilyStrip: the heading", () => {
  it("is a card titled 'Family Account' with its one-line sub-title", () => {
    mount();
    const strip = screen.getByTestId("family-strip");
    expect(within(strip).getByRole("heading", { level: 2, name: "Family Account" })).toBeInTheDocument();
    expect(within(strip).getByText("Manage family members and their access")).toBeInTheDocument();
  });

  it("has a Manage Members button that calls onManage", () => {
    mount();
    fireEvent.click(screen.getByRole("button", { name: "Manage Members" }));
    expect(onManage).toHaveBeenCalledTimes(1);
    expect(onSelect).not.toHaveBeenCalled();
    expect(onAddStatement).not.toHaveBeenCalled();
  });
});

describe("FamilyStrip: the people", () => {
  it("shows one tile per member, in order, with the first name and no '(Me)'", () => {
    mount();
    const list = screen.getByRole("list", { name: "Family members" });
    expect(within(list).getAllByTestId("strip-name").map(name => name.textContent)).toEqual(["Siddharth", "Aditi", "Ramesh"]);
  });

  it("labels the self member Admin and the others Member, the Admin in the brand green text", () => {
    mount();
    const labels = screen.getAllByTestId("strip-label");
    expect(labels.map(label => label.textContent)).toEqual(["Admin", "Member", "Member"]);
    expect(labels[0]).toHaveClass("text-[var(--pos-text)]");
    expect(labels[1]).toHaveClass("text-[var(--ui-text-muted)]");
    expect(labels[2]).toHaveClass("text-[var(--ui-text-muted)]");
  });

  it("labels by relationship, not by position: a self member in the middle is still the only Admin", () => {
    mount([HOUSEHOLD_FIXTURE[1], HOUSEHOLD_FIXTURE[0], HOUSEHOLD_FIXTURE[2]]);
    expect(screen.getAllByTestId("strip-label").map(label => label.textContent)).toEqual(["Member", "Admin", "Member"]);
  });

  it("draws an initials avatar per person, hidden from assistive technology, each in its own colour by position", () => {
    mount();
    const list = screen.getByRole("list", { name: "Family members" });
    const avatars = within(list).getAllByTestId("initials-avatar");
    expect(avatars.map(avatar => avatar.textContent)).toEqual(["SS", "AS", "RS"]);
    expect(avatars.map(avatar => avatar.getAttribute("data-tone"))).toEqual(["0", "1", "2"]);
    for (const avatar of avatars) expect(avatar).toHaveAttribute("aria-hidden", "true");
  });

  it("each person is a button named 'Show <name> in the list' that calls onSelect with that member's id", () => {
    mount();
    fireEvent.click(screen.getByRole("button", { name: "Show Aditi Surve in the list" }));
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect).toHaveBeenCalledWith("m-spouse");
    fireEvent.click(screen.getByRole("button", { name: "Show Siddharth Surve in the list" }));
    expect(onSelect).toHaveBeenLastCalledWith("m-self");
    expect(screen.getAllByTestId("strip-member")).toHaveLength(3);
  });

  it("a one-person household shows that person and the Add family member tile", () => {
    mount(HOUSEHOLD_SOLO_FIXTURE);
    expect(screen.getAllByTestId("strip-member")).toHaveLength(1);
    expect(screen.getByTestId("mf-a-add-tile")).toBeInTheDocument();
  });
});

describe("FamilyStrip: the Add family member tile", () => {
  it("is the last tile, dashed, with 'Add family member' and 'Name and relation'", () => {
    mount();
    const tile = screen.getByTestId("mf-a-add-tile");
    expect(tile.tagName).toBe("BUTTON");
    expect(tile).toHaveAccessibleName("Add family member");
    expect(within(tile).getByText("Add family member", { exact: true })).toBeInTheDocument();
    expect(within(tile).getByText("Name and relation", { exact: true })).toBeInTheDocument();
    expect(tile.innerHTML).toContain("border-dashed");
    const items = within(screen.getByRole("list", { name: "Family members" })).getAllByRole("listitem");
    expect(items).toHaveLength(4);
    expect(items[3]).toContainElement(tile);
  });

  it("calls the dialog-opening callback when pressed", () => {
    mount();
    fireEvent.click(screen.getByTestId("mf-a-add-tile"));
    expect(onAddStatement).toHaveBeenCalledTimes(1);
    expect(onSelect).not.toHaveBeenCalled();
  });

  it("offers Add family member as the only tile with no members", () => {
    mount([]);
    expect(screen.queryAllByTestId("strip-member")).toHaveLength(0);
    expect(screen.getByTestId("mf-a-add-tile")).toBeInTheDocument();
    expect(screen.getByText("Add family member", { exact: true })).toBeInTheDocument();
  });

  it("its icon is hidden from assistive technology", () => {
    mount();
    for (const icon of screen.getByTestId("mf-a-add-tile").querySelectorAll("svg")) expect(icon).toHaveAttribute("aria-hidden", "true");
  });
});
