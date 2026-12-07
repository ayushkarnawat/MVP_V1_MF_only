import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { exploreHomeCopy } from "../exploreCopy";
import { StatementPrompt } from "./StatementPrompt";

it("makes the statement prompt a named button that uploads once", () => {
  const onUpload = vi.fn();
  render(<StatementPrompt onUpload={onUpload} />);
  const prompt = screen.getByRole("button", { name: new RegExp(exploreHomeCopy.unlock) });
  expect(prompt).toHaveAttribute("type", "button");
  expect(prompt).toHaveAttribute("data-testid", "ex-home-prompt");
  fireEvent.click(prompt);
  expect(onUpload).toHaveBeenCalledExactlyOnceWith();
});
