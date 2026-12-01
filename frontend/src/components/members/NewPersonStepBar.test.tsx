import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { members } from "@/features/profile-v2/fixtures/addMember";
import { noStatementsFresh } from "@/features/profile-v2/fixtures/noStatements";
import { NewPersonStepBar } from "./NewPersonStepBar";

describe("NewPersonStepBar", () => {
  it("step_bar_marks_two_done_and_one_current", () => {
    const onSkip = vi.fn();
    const member = { ...noStatementsFresh.member, ...members[3], relationship_other_label: null };
    render(<NewPersonStepBar member={member} onSkip={onSkip} />);
    const steps = within(screen.getByTestId("mf-am-steps")).getAllByTestId("mf-am-step");
    expect(steps).toHaveLength(3);
    expect(steps.map(step => step.getAttribute("data-state"))).toEqual(["done", "done", "current"]);
    for (const [index, text] of ["Who", "Add person", "Their statement"].entries()) {
      expect(within(steps[index]).getByText(text, { exact: true })).toBeInTheDocument();
    }
    for (const step of steps.slice(0, 2)) {
      expect(step.querySelector("svg")).not.toBeNull();
      expect(step.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
    }
    expect(within(steps[2]).getByText("3", { exact: true })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Arjun is added. Now their statement" })).toBeInTheDocument();
    expect(screen.getByText("Arjun Sharma · Child. You came from Add data, so we carry on to the upload.", { exact: true })).toBeInTheDocument();
    expect(screen.getByText("Skip for now and Arjun stays on Family Members with a reminder.", { exact: true })).toBeInTheDocument();
    const skip = screen.getByTestId("mf-am-skip");
    expect(skip).toHaveAccessibleName("Skip");
    expect(skip).toHaveAttribute("data-clickable");
    expect(skip).toHaveAttribute("data-effect", "navigate");
    fireEvent.click(skip);
    expect(onSkip).toHaveBeenCalledOnce();
  });
});
