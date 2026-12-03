import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ImportFlow } from "./ImportFlow";
import { setPendingImportFile, takePendingImportFile } from "../../lib/pendingImportFile";
vi.mock("./useImportOrchestration", () => ({ useImportOrchestration: () => ({ flow: { stage: "upload" }, upload: vi.fn(), cancelImport: vi.fn(), dialogs: null }) }));
vi.mock("./TwoPathImportContainer", () => ({ TwoPathImportContainer: ({ initialFile, defaultTab }: { initialFile?: File; defaultTab?: string }) => <div data-testid="handoff" data-tab={defaultTab}>{initialFile?.name}</div> }));
it("takes the file exactly once and opens the normal password/upload flow", () => {
  const file = new File(["synthetic"], "CAS.pdf", { type: "application/pdf" });
  setPendingImportFile(file);
  const first = render(<ImportFlow householdMemberId="m" />);
  expect(screen.getByTestId("handoff")).toHaveTextContent("CAS.pdf");
  expect(screen.getByTestId("handoff")).toHaveAttribute("data-tab", "upload");
  expect(takePendingImportFile()).toBeNull();
  first.unmount(); render(<ImportFlow householdMemberId="m" />);
  expect(screen.getByTestId("handoff")).not.toHaveTextContent("CAS.pdf");
});
