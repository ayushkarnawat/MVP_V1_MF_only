import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Combobox } from "./Combobox";

const items = ["Meridian", "Harbor", "Northwind"];

describe("Combobox", () => {
  it("connects combobox, listbox, active option and keyboard selection", () => {
    const onSelect = vi.fn();
    render(<Combobox items={items} onSelect={onSelect} render={item => item} ariaLabel="Fund house" />);
    const box = screen.getByRole("combobox", { name: "Fund house" });
    expect(box).toHaveAttribute("aria-expanded", "false");
    fireEvent.keyDown(box, { key: "ArrowDown" });
    const list = screen.getByRole("listbox");
    expect(box).toHaveAttribute("aria-controls", list.id);
    expect(box).toHaveAttribute("aria-expanded", "true");
    expect(box).toHaveAttribute("aria-activedescendant", screen.getByRole("option", { name: "Meridian" }).id);
    fireEvent.keyDown(box, { key: "ArrowDown" });
    expect(box).toHaveAttribute("aria-activedescendant", screen.getByRole("option", { name: "Harbor" }).id);
    fireEvent.keyDown(box, { key: "End" });
    expect(box).toHaveAttribute("aria-activedescendant", screen.getByRole("option", { name: "Northwind" }).id);
    fireEvent.keyDown(box, { key: "Home" });
    fireEvent.keyDown(box, { key: "ArrowUp" });
    fireEvent.keyDown(box, { key: "Enter" });
    expect(onSelect).toHaveBeenCalledExactlyOnceWith("Northwind");
    expect(box).toHaveTextContent("Northwind");
    expect(box).toHaveAttribute("aria-expanded", "false");
    expect(box).not.toHaveAttribute("aria-activedescendant");
  });
  it("closes with Escape, Tab and outside focus without committing", () => {
    const onSelect = vi.fn();
    render(<Combobox items={items} onSelect={onSelect} render={item => item} ariaLabel="Fund house" />);
    const box = screen.getByRole("combobox");
    fireEvent.keyDown(box, { key: "ArrowUp" });
    fireEvent.keyDown(box, { key: "Escape" });
    expect(screen.queryByRole("listbox")).toBeNull();
    fireEvent.click(box);
    fireEvent.keyDown(box, { key: "Tab" });
    expect(screen.queryByRole("listbox")).toBeNull();
    fireEvent.click(box);
    fireEvent.blur(box, { relatedTarget: document.body });
    expect(screen.queryByRole("listbox")).toBeNull();
    expect(onSelect).not.toHaveBeenCalled();
  });
  it("supports pointer selection and unique ids for multiple instances", () => {
    const onSelect = vi.fn();
    render(<><Combobox items={items} onSelect={onSelect} render={item => item} ariaLabel="First" /><Combobox items={items} onSelect={onSelect} render={item => item} ariaLabel="Second" /></>);
    const first = screen.getByRole("combobox", { name: "First" });
    const second = screen.getByRole("combobox", { name: "Second" });
    expect(first.getAttribute("aria-controls")).not.toBe(second.getAttribute("aria-controls"));
    fireEvent.click(first);
    fireEvent.click(screen.getByRole("option", { name: "Harbor" }));
    expect(onSelect).toHaveBeenCalledExactlyOnceWith("Harbor");
  });
  it("never references a missing option when items become empty", () => {
    const onSelect = vi.fn();
    const { rerender } = render(<Combobox items={items} onSelect={onSelect} render={item => item} ariaLabel="Fund house" />);
    const box = screen.getByRole("combobox");
    fireEvent.keyDown(box, { key: "End" });
    rerender(<Combobox items={[]} onSelect={onSelect} render={item => item} ariaLabel="Fund house" />);
    fireEvent.keyDown(box, { key: "Enter" });
    expect(box).not.toHaveAttribute("aria-activedescendant");
    expect(onSelect).not.toHaveBeenCalled();
  });
});
