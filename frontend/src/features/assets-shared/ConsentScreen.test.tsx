import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ConsentScreen, type ConsentScreenProps } from "./ConsentScreen";

function setup(overrides: Partial<ConsentScreenProps> = {}) {
  const onAgree = vi.fn();
  const onCancel = vi.fn();
  const props: ConsentScreenProps = {
    eyebrow: "Before you add gold or property",
    title: "Track your gold and property",
    helper: "Read this once. You can withdraw at any time from Profile.",
    content: [
      "**Private to your family; stored only with your consent**",
      "Used for your estimated values and reminders you choose",
      "**Withdrawing deletes this data permanently**",
    ].join("\n"),
    agreeLabel: "I agree.",
    privacyPolicyLabel: "Privacy Policy",
    privacyPolicyHref: "/privacy-policy",
    cancelLabel: "Not now",
    confirmLabel: "Agree and continue",
    onAgree,
    onCancel,
    ...overrides,
  };
  const view = render(<ConsentScreen {...props} />);
  return { ...view, onAgree, onCancel };
}

describe("ConsentScreen (A2-1)", () => {
  it("renders_bullets_without_markdown_marks", () => {
    const { container } = setup();
    expect(container.textContent).not.toContain("**");
    expect(screen.getByText("Private to your family; stored only with your consent")).toBeInTheDocument();
  });

  it("first_bullet_is_one_column", () => {
    setup({
      content: "Gold: type, weight, purity, purchase details\nWithdrawing deletes this data permanently",
    });
    const firstBullet = screen.getAllByTestId("qf-consent-bullet")[0];
    expect(within(firstBullet).getByText("Gold: type, weight, purity, purchase details")).toBeInTheDocument();
    expect(firstBullet.querySelectorAll("span")).toHaveLength(2);
  });

  it("agree_disabled_until_checked", () => {
    const { onAgree } = setup();
    const checkbox = screen.getByTestId("qf-consent-agree");
    const submit = screen.getByTestId("qf-consent-submit");
    expect(checkbox).not.toBeChecked();
    expect(submit).toBeDisabled();
    fireEvent.click(checkbox);
    expect(checkbox).toBeChecked();
    expect(submit).toBeEnabled();
    fireEvent.click(submit);
    expect(onAgree).toHaveBeenCalledOnce();
    fireEvent.click(checkbox);
    expect(submit).toBeDisabled();
  });

  it("withdraw_warning_is_neutral_box_with_bold_text", () => {
    setup();
    const box = screen.getByTestId("qf-consent-withdraw-warning");
    expect(box.className).toContain("bg-[var(--ui-card)]");
    expect(box.className).toContain("border-[var(--ui-border)]");
    expect(box.className).not.toContain("neg-bg");
    expect(box.className).not.toContain("warn-bg");
    const text = within(box).getByText("Withdrawing deletes this data permanently");
    expect(text.className).toContain("font-bold");
  });

  it("renders loading, error, and withdrawn states", () => {
    const { rerender } = setup({ loading: true });
    expect(screen.getByTestId("qf-consent-submit")).toBeDisabled();
    expect(screen.getByTestId("qf-consent-agree")).toBeDisabled();

    rerender(
      <ConsentScreen
        title="Track your gold and property"
        content="Private to your family"
        agreeLabel="I agree."
        privacyPolicyLabel="Privacy Policy"
        privacyPolicyHref="/privacy-policy"
        cancelLabel="Not now"
        confirmLabel="Agree and continue"
        error="Could not save consent."
        onAgree={vi.fn()}
        onCancel={vi.fn()}
      />
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Could not save consent.");

    rerender(
      <ConsentScreen
        title="Track your gold and property"
        content="Private to your family"
        agreeLabel="I agree."
        privacyPolicyLabel="Privacy Policy"
        privacyPolicyHref="/privacy-policy"
        cancelLabel="Not now"
        confirmLabel="Agree and continue"
        withdrawn
        onAgree={vi.fn()}
        onCancel={vi.fn()}
      />
    );
    expect(screen.getByRole("status")).toBeInTheDocument();
  });
});
