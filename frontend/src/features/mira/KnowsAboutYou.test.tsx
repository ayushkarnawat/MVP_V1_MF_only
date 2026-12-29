import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { k6 } from "./fixtures/k6";
import { KnowsAboutYou } from "./KnowsAboutYou";

const block = k6.turns[0].blocks[0];
const rows = block.type === "rows" ? block.rows : [];
const COLLEGE = "You are saving for Aarav’s college, 2032";

function show(ok = true) {
  const onReact = vi.fn().mockResolvedValue(ok);
  const onChange = vi.fn().mockResolvedValue(ok);
  render(<KnowsAboutYou rows={rows} onReact={onReact} onChange={onChange} />);
  return { onReact, onChange };
}

describe("KnowsAboutYou (k6)", () => {
  it("Forget hides the memory once the server has it, and Undo brings it back", async () => {
    const { onReact } = show();
    fireEvent.click(screen.getAllByRole("button", { name: "Forget" })[0]);
    await waitFor(() => expect(screen.queryByText(COLLEGE)).toBeNull());
    expect(onReact.mock.calls[0][0]).toMatchObject({ target: "memory", id: "mem-1", value: "forget" });
    act(() => (onReact.mock.calls[0][1] as () => void)());
    expect(await screen.findByText(COLLEGE)).toBeInTheDocument();
  });

  it("a memory stays when forgetting failed", async () => {
    const { onReact } = show(false);
    fireEvent.click(screen.getAllByRole("button", { name: "Forget" })[0]);
    await waitFor(() => expect(onReact).toHaveBeenCalled());
    expect(screen.getByText(COLLEGE)).toBeInTheDocument();
  });

  it("Change opens the text and saves the new one", async () => {
    const { onReact, onChange } = show();
    fireEvent.click(screen.getAllByRole("button", { name: "Change" })[0]);
    fireEvent.change(screen.getByRole("textbox", { name: "What should I remember?" }), { target: { value: "College is in 2033" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("College is in 2033")).toBeInTheDocument();
    expect(onChange).toHaveBeenCalledWith("mem-1", "College is in 2033");
    expect(onReact).not.toHaveBeenCalled();
  });
});
