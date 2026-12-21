import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AttachmentChip } from "./AttachmentChip";
import { ATTACHMENT } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
afterEach(cleanup);
it("opens the supplied document and removes only that attachment", () => {
  const open = vi.fn(), remove = vi.fn();
  render(<AttachmentChip attachment={ATTACHMENT} onOpen={open} onRemove={remove} />);
  expect(screen.getByTestId("mf-02-attachment")).toHaveTextContent(ATTACHMENT.name);
  fireEvent.click(screen.getByRole("button", { name: ATTACHMENT.name })); expect(open).toHaveBeenCalledWith(ATTACHMENT.id);
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_remove })); expect(remove).toHaveBeenCalledWith(ATTACHMENT.id);
});
