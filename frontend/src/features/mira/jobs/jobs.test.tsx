import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../lib/apiClient";
import * as jobsApi from "../jobsApi";
import type { Job } from "../types";
import { Activity } from "./Activity";
import { DropAnywhere } from "./DropAnywhere";
import { JobCard } from "./JobCard";

function makeReadyJob(overrides: Partial<Job> = {}): Job {
  return {
    id: "job-1",
    kind: "statement",
    status: "ready",
    title: "CAMS statement",
    person: "Rohan",
    steps: [{ label: "14 are new, in 3 funds", mark: "ok" }],
    fields: [],
    papers: [],
    blocks: [],
    needs: null,
    toast: "14 transactions added for Rohan",
    can_undo: true,
    ...overrides,
  };
}

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("Packet F7: Jobs, SafePassword, DropAnywhere, Activity", () => {
  // [RF]
  it("two taps on yes send one request", async () => {
    let resolveConfirm!: (j: Job) => void;
    const confirmSpy = vi.spyOn(jobsApi, "confirmJob").mockImplementation(
      () => new Promise<Job>(res => { resolveConfirm = res; }),
    );

    render(<JobCard job={makeReadyJob()} />);
    const yesBtn = screen.getByRole("button", { name: "Yes" });
    fireEvent.click(yesBtn);
    fireEvent.click(yesBtn);

    expect(confirmSpy).toHaveBeenCalledTimes(1);
    await act(async () => {
      resolveConfirm(makeReadyJob({ status: "done" }));
    });
  });

  // [RF]
  it("yes after a lost connection asks for the job before sending again", async () => {
    const confirmSpy = vi
      .spyOn(jobsApi, "confirmJob")
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(makeReadyJob({ status: "done" }));
    const getSpy = vi.spyOn(jobsApi, "getJob").mockResolvedValue(makeReadyJob({ status: "ready" }));

    render(<JobCard job={makeReadyJob()} />);
    const yesBtn = screen.getByRole("button", { name: "Yes" });

    fireEvent.click(yesBtn);
    await waitFor(() => expect(screen.getByRole("alert")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Yes" }));
    await waitFor(() => expect(getSpy).toHaveBeenCalledWith("job-1"));
    expect(confirmSpy).toHaveBeenCalledTimes(2);
  });

  it("password is not in state, storage, messages or errors after sending", async () => {
    const secret = "S3cr3t!Pass";
    const patchSpy = vi
      .spyOn(jobsApi, "patchJob")
      .mockResolvedValue(makeReadyJob({ status: "ready", needs: null }));

    const { container } = render(
      <JobCard
        job={makeReadyJob({
          status: "needs",
          needs: { kind: "password", text: "This PDF needs a password" },
        })}
      />,
    );

    const input = screen.getByLabelText("Password", { selector: "input" }) as HTMLInputElement;
    fireEvent.change(input, { target: { value: secret } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() => expect(patchSpy).toHaveBeenCalledWith("job-1", { password: secret }));
    expect(input.value).toBe("");
    expect(container.textContent).not.toContain(secret);
    expect(JSON.stringify(localStorage)).not.toContain(secret);
    expect(JSON.stringify(sessionStorage)).not.toContain(secret);
  });

  it("wrong password asks again", async () => {
    vi.spyOn(jobsApi, "patchJob").mockResolvedValue(
      makeReadyJob({
        status: "needs",
        needs: { kind: "password", text: "That password did not open the file. Try again." },
      }),
    );

    const onUpdate = vi.fn();
    render(
      <JobCard
        job={makeReadyJob({
          status: "needs",
          needs: { kind: "password", text: "This PDF needs a password" },
        })}
        onUpdate={onUpdate}
      />,
    );

    const input = screen.getByLabelText("Password", { selector: "input" }) as HTMLInputElement;
    fireEvent.change(input, { target: { value: "wrong" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent("That password did not open the file. Try again."),
    );
    expect(input.value).toBe("");
  });

  it("21 files says 20 at most", () => {
    const onFiles = vi.fn();
    const onError = vi.fn();
    render(<DropAnywhere enabled onFiles={onFiles} onError={onError} />);

    const files = Array.from({ length: 21 }, (_, i) => new File(["x"], `f${i}.pdf`, { type: "application/pdf" }));
    fireEvent.drop(window, { dataTransfer: { files } });

    expect(onFiles).not.toHaveBeenCalled();
    expect(onError).toHaveBeenCalledWith("20 files at most.");
  });

  it("drop on another page while Mira is closed does nothing", () => {
    const onFiles = vi.fn();
    render(<DropAnywhere enabled={false} onFiles={onFiles} />);

    const files = [new File(["x"], "cas.pdf", { type: "application/pdf" })];
    fireEvent.drop(window, { dataTransfer: { files } });

    expect(onFiles).not.toHaveBeenCalled();
  });

  it("undo shows what came back", async () => {
    const undoneJob = makeReadyJob({ status: "undone", toast: "Taken back. Nothing was kept.", can_undo: false });
    vi.spyOn(jobsApi, "listJobs").mockResolvedValue([makeReadyJob({ status: "done" })]);
    vi.spyOn(jobsApi, "undoJob").mockResolvedValue(undoneJob);

    const onUndone = vi.fn();
    render(<Activity onUndone={onUndone} />);

    const undoBtn = await screen.findByRole("button", { name: "Undo" });
    fireEvent.click(undoBtn);

    await waitFor(() => expect(onUndone).toHaveBeenCalledWith(undoneJob));
    expect(screen.getByText("Taken back. Nothing was kept.")).toBeInTheDocument();
  });

  it("changed preview shows notice and refreshed job", async () => {
    vi.spyOn(jobsApi, "confirmJob").mockRejectedValue(
      new ApiError(409, { code: "changed", message: "Changed" }),
    );
    const refreshed = makeReadyJob({ title: "Updated preview" });
    vi.spyOn(jobsApi, "getJob").mockResolvedValue(refreshed);
    const onUpdate = vi.fn();

    render(<JobCard job={makeReadyJob()} onUpdate={onUpdate} />);
    fireEvent.click(screen.getByRole("button", { name: "Yes" }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Something changed since. Please look again."));
    expect(onUpdate).toHaveBeenCalledWith(refreshed);
  });
});
